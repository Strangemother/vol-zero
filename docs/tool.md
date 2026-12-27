# The `tool` command

> The `tool` command offers a shortcut for a range of compile tools, once installed you can manage the devlopment lifecycle with `$ tool [command]`

Install the project helper from the repository root:

```sh
pip install -e tools/app
```

Typically ran in the root of the workspace, common workflows include:

```sh
tool first_time

tool compile
tool compile app

tool cleanup
tool cleanup --hard

tool run
tool run app
tool run --no-display
tool run oraclebox

tool cr
tool lcr
```

Short aliases are available as `tool l`, `tool c`, `tool f`, and `tool r`.


To quickfire changes, the common kernel workflow is, compile and run:

```sh
tool c # compile 
tool r vbox # run vbox 
tool run --no-display # alternative  run 
```

## First run

the `first_time` command prepares the requirements and dependences to compile VOL

```sh
tool first_time 
```

+ Windows: Consider [windows-wsl.md](windows-wsl.md). run from **Ubuntu** on WSL2 (not from Git CMD, PowerShell, or
MSYS2)
+ Linux: it installs build requirements and Nim, builds the kernel, and starts QEMU.

## Install Nim Command

Use `tool install nim`, to install and configure the required Nim toolchain

+ `tool i nim`, or simply `tool i` 
+ Does not build. 
+ also links `nim` and `nimble` in `$HOME/.local/bin`
  + adds that directory to `PATH` when necessary.

## Compile and Run

The hosted workflow must be compiled before it is run:

```sh
tool compile app
tool run app
```

+ The executable is written to `dist/vol-hosted-{version}-{build_count}`. 
+ The freestanding OS workflow remains the default for 
  + `tool compile` and `tool run`
  + Or `tool cr`
  + Or `tool lcr`. 
+ The aliases `tool arc` and `tool alcr` target the hosted workflow. 

