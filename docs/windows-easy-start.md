# Easy Windows Start. 

The bump steps for compiling and running on Windows.

## download the source.

Easy.

## build and run

WSL is the way forward, we'll bump our way through it.

In my normal "git cmd" I'd activate the env and check python.

```
C:\dev\vol-zero>ls
LICENSE       dist      docs  env_win       kernel ...
C:\dev\vol-zero>env_win\Scripts\activate

(env_win) C:\dev\vol-zero>which python
/c/dev/vol-zero/env_win/Scripts/python
```

However, this doesn't provide WSL (easy way to run Linux).

### Using WSL


#### Powershell (admin)

Ensure WSL is installed and running.  This is done in PowerShell as an administator.

```powershell
wsl --install -d Ubuntu
wsl --list --verbose
wsl --set-version Ubuntu 2
```

This should show Ubuntu running and ready to use.

```
PS C:\Windows\system32> wsl --list --verbose
  NAME      STATE           VERSION
* Ubuntu    Running         2
PS C:\Windows\system32>
```

Enter WSL with:

1. Run "Ubuntu" from the start menu.
2. Open a **terminal** and run `wsl`.

**terminal** can be

1. Powershell (no admin needed)
    
    ```
    Windows PowerShell
    Copyright (C) Microsoft Corporation. All rights reserved.

    Try the new cross-platform PowerShell https://aka.ms/pscore6

    PS C:\Users\Clara> wsl
    clara@DESKTOP-TMOHNFB:/mnt/c/Users/Clara$
    ```

2. Git CMD

   ```
   C:\Users\Clara>wsl
   clara@DESKTOP-TMOHNFB:/mnt/c/Users/Clara$
   ```

3. Windows Terminal

    ```
    Microsoft Windows [Version 10.0.19045.6466]
    (c) Microsoft Corporation. All rights reserved.

    C:\Users\Clara>wsl
    clara@DESKTOP-TMOHNFB:/mnt/c/Users/Clara$
    ```


---

And so the easiest method is to use WSL from any terminal.

- Use my normal terminal and run `wsl` to enter Linux.

```bash
C:\Users\Clara>cd C:\dev\vol-zero
C:\dev\vol-zero>wsl

clara@DESKTOP-TMOHNFB:/mnt/c/dev/vol-zero$ . env/bin/activate
(env) clara@DESKTOP-TMOHNFB:/mnt/c/dev/vol-zero$ tool -h
usage: run "tool -h" for help text.

    tool f          # first time install
...
```

And running a vbox:

```bash
(env) clara@DESKTOP-TMOHNFB:/mnt/c/dev/vol-zero$ tool r vbox --serial tcp

+ /mnt/c/Program Files/Oracle/VirtualBox/VBoxManage.exe list vms
+ /mnt/c/Program Files/Oracle/VirtualBox/VBoxManage.exe list vms
+ /mnt/c/Program Files/Oracle/VirtualBox/VBoxManage.exe showvminfo VOL 0.1.0 --machinereadable
+ /mnt/c/Program Files/Oracle/VirtualBox/VBoxManage.exe modifyvm VOL 0.1.0 --memory 256 --ostype Other_64 --vram 50 --graphicscontroller vboxvga --ioapic on --cpus 2 --boot1 dvd --boot2 disk --boot3 none --boot4 none --audio-driver none --uart1 0x3F8 4 --uartmode1 tcpserver 1234
+ /mnt/c/Program Files/Oracle/VirtualBox/VBoxManage.exe storageattach VOL 0.1.0 --storagectl SATA --port 0 --device 0 --type dvddrive --medium C:\dev\vol-zero\dist\vol-kernel-0.1.0-142.iso
+ /mnt/c/Program Files/Oracle/VirtualBox/VBoxManage.exe startvm VOL 0.1.0 --type gui

Waiting for VM "VOL 0.1.0" to power on...
VM "VOL 0.1.0" has been successfully started.
```