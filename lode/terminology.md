# Terminology

Domain-specific terms used in the build system.

## Compiler Terms

- **XC8** - Microchip's C compiler for PIC18 architecture
- **compiler** - Development driver selection: `legacy` runs `xc8`, `clang` runs `xc8-cc`. Release runs `xc8`.
- **standard** - Language mode (`c89` or `c99`) for either profile. On XC8 2.45 for PIC18, this selects the frontend.

## Build Terms

- **Development Build** - Firmware with full debugging features (shell, logging, JUDI)
- **Release Build** - Production firmware with minimal features
- **Skip Rules** - Project-relative path globs excluding sources from either profile. [Migrate regex rules when updating a pin](configure.md#skip-rules).

## Code Generation Terms

- **Cog** - Python code generator ([nedbatchelder.com/code/cog](https://nedbatchelder.com/code/cog/))
- **Cogfile** - File processed by cog; listed in `cogfiles.txt`
- **pinmap.py** - Python file defining pin assignments
- **PPS_INPUT/PPS_OUTPUT** - Macros for peripheral pin selection

## Configuration Terms

- **project.yaml** - Project configuration file (name, version, build settings)
- **upload.json** - Programmer command mappings