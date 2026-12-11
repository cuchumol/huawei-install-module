import pandas as pd
import netmiko
from concurrent.futures import ThreadPoolExecutor, ALL_COMPLETED, wait
import ftputil
from dataclasses import asdict
from getpass import getpass
from jinja2 import Template
import os
from pathlib import Path
from datetime import datetime
import logging
from constants import (
    FTP_USER_TEMPLATE, UNDO_FTP_USER_TEMPLATE, TEMPLATES_DIR,
    FTP_PASSWORD, FTP_USER,
    LOG_DIR, MODULE_PATH, MODULE_NAME, REMOTE_DIR, RESULT_DIR, DEFAULT_WORKERS
)
from inventory import load_devices
from models import *


log = logging.getLogger(__name__)



def load_template(file_template, **kwargs):
    with open(file_template, 'r') as f:
        template_content = f.read()
    template = Template(template_content)
    rendered = template.render(**kwargs)
    return rendered.splitlines()




def install_module(config: Config, device: Device, ftp_user_config_commands: list[str], undo_ftp_user_config_commands: list[str]) -> Result:
    
    
    parameters = {
        'device_type': 'huawei',
        'host': device.ip,
        'username': config.user,
        'password': config.password,
        'port': 22,
        'session_log': f'{str(config.log_directory)}/{device.hostname}.txt'
    }


    result = Result(hostname=device.hostname, ip=device.ip)


    connection = None
    if_ftp_config = False

    try:
        connection = netmiko.ConnectHandler(**parameters)

        # add ftp config
        result.status = Status.FAIL_FTP_CONFIG
        connection.enable()
        if_ftp_config = True

        
        output = connection.send_config_set(ftp_user_config_commands, cmd_verify=False)


        if 'error' in output.lower():
            result.message = 'error in ftp config output'

            return result


        # ftp load file

        result.status = Status.FAIL_UPLOAD


        try:
            with ftputil.FTPHost(device.ip, config.ftp_user, config.ftp_password) as host:
                host.upload(str(config.module_path), f"{config.remote_directory}/{config.module_name}")
        except Exception as e:
            result.message = f"\n{device.hostname} ({device.ip}) except Exception during transmission file : {e}"
            return result



        # module activation

        result.status = Status.FAIL_INSTALL

        output = connection.send_command(f'install-module {config.module_name}')
        output = output.split('\n')[-1].split(':')[-1].strip()

        if 'Succeeded' in output:
            result.status = Status.OK

            output = connection.send_command(f'install-module {config.module_name} next-startup')
            output = output.split('\n')[-1].split(':')[-1].strip()
            
            
            result.next_startup = Status.OK if 'Succeeded' in output else Status.PARTIAL
            
            if result.next_startup == Status.PARTIAL:
                result.message = f'Next-startup: {output}. Install next-startup MANUALLY'



        

        

    except Exception as exp:
        log.error(f'Exception {device.hostname} ({device.ip}) : {exp}')
        result.message = str(exp)

    finally:
        if connection is not None:
            if if_ftp_config:
                
                # delete ftp config
                try:
                    output = connection.send_config_set(undo_ftp_user_config_commands, cmd_verify=False)

                    if 'error' in output.lower():
                        result.cleanup = Cleanup.FAILED
                        log.error(f"\n{device.hostname} ({device.ip}) cannot commit undo ftp config, CHECK MANUALLY\n")
                    else:
                        result.cleanup = Cleanup.OK

                except Exception as exp:
                    result.cleanup = Cleanup.FAILED

                    log.error(f"\n{device.hostname} ({device.ip}) FTP cleanup failed, CHECK MANUALLY: {exp}\n")

            try:
                connection.disconnect()
            except Exception:
                pass

    log.info(f"{device.hostname} ({device.ip}): installation - {result.status}, next-startup - {result.next_startup}")
    return result



def main() -> None:
    os.makedirs(LOG_DIR, exist_ok=True)

    if not Path(MODULE_PATH).is_file():
        log.error("Module file not found: %s", MODULE_PATH)
        return



    logging.basicConfig(
        level=logging.INFO, 
        format="%(asctime)s %(levelname)s [%(threadName)s] %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(LOG_DIR / "run.log", encoding="utf-8"),
        ],
    )
    if not Path(MODULE_PATH).is_file():
            log.error("Module file not found: %s", MODULE_PATH)
            return
    


    user = input("Input user: ")
    password = getpass("Input password: ")


    device_filename = Path(input("Input filename with devices in yaml format: "))
    if device_filename.is_file() and Path(device_filename).suffix in ('.yaml', '.yml'): 

        try:
            devices = load_devices(device_filename)
        except Exception as exp:
            log.error(f"Exception during parsing {str(device_filename)}: {exp}")
            return


        ftp_user_config_commands = load_template(TEMPLATES_DIR / FTP_USER_TEMPLATE, ftp_user=FTP_USER, ftp_password=FTP_PASSWORD)
        undo_ftp_user_config_commands = load_template(TEMPLATES_DIR / UNDO_FTP_USER_TEMPLATE, ftp_user=FTP_USER)


        
        # df = pd.read_excel(filename)
        if input("Continue (y/n)? ").lower() == 'y':
            
            config = Config(
                    user=user, password=password, ftp_user=FTP_USER, ftp_password=FTP_PASSWORD, 
                    module_path=MODULE_PATH, module_name=MODULE_NAME, remote_directory=REMOTE_DIR, log_directory=LOG_DIR
                    )
            
            with ThreadPoolExecutor(max_workers=DEFAULT_WORKERS) as executor:
                future_list = [executor.submit(install_module, config, device, ftp_user_config_commands, undo_ftp_user_config_commands) 
                        for device in devices]
               # wait(future_list, return_when=ALL_COMPLETED)


            results = [future.result() for future in future_list]
            df_results = pd.DataFrame([asdict(r) for r in results])



            log.info("\n=== Summary ===")
            log.info(df_results['status'].value_counts().to_string())

            cleanup_failed = df_results[df_results['cleanup'] == Cleanup.FAILED]
            if not cleanup_failed.empty:
                log.warning("\nFTP was NOT removed, check manually:")
                log.warning(cleanup_failed[['hostname', 'ip']].to_string(index=False))

            os.makedirs(RESULT_DIR, exist_ok=True)

            result_xlsx = RESULT_DIR / f"install_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.xlsx"
            df_results.to_excel(result_xlsx, index=False)

            log.info(f'Results saved in {str(result_xlsx)}')
    else:

        log.error(f"Cannot find device file or incorrect suffix {device_filename}")

if __name__ == '__main__':
    main()
   
        