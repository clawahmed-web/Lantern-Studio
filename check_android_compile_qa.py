"""Compile a synthetic public fixture with diagnostic output; no user story or signing key."""
from check_android_build import CONFIG
from android_template import stage_player
from android_build import toolchain
import subprocess

def main():
    tools=toolchain()
    with stage_player(config=CONFIG) as work:
        subprocess.run([str(tools['gradle']),':app:assembleRelease','--console=plain',
                        '--no-daemon','--stacktrace'],cwd=work,check=True,timeout=900)
    print('PASS standalone synthetic fixture compilation')

if __name__=='__main__':
    main()
