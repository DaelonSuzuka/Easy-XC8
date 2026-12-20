# Toolchain Module Summary

Custom Python-based build system wrapping Microchip XC8 compiler. Uses Make for orchestration and Python for build logic, configuration, and code generation.

## Architecture

```mermaid
flowchart TD
    A[make compile] --> B[venv setup]
    B --> C[cogapp - code generation]
    C --> D[compile.py]
    D --> E{compiler?}
    E -->|legacy| F[xc8 command]
    E -->|clang| G[xc8-cc command]
    F --> H[project.hex]
    G --> H
    
    I[make release] --> J[release.py]
    J --> K[Build with release settings]
    K --> L[Rename: name_vX.Y_chip.hex]
```

## Make Targets

| Target | Purpose |
|--------|---------|
| `make compile` | Build development hex |
| `make upload` | Flash **development** hex to local dev board/interposer |
| `make release` | Build release hex (optimized, no debug), renamed with version |
| `make program` | Flash **release** hex to chip (for shop bulk programmer) |
| `make clean` | Remove build artifacts |
| `make lint` | Run cppcheck static analysis |
| `make test` | Host unit tests for pure modules (`*_test.c`) |
| `make env` | Generate .vscode/c_cpp_properties.json (IntelliSense config) |

Host tests: [host-tests.md](host-tests.md). Zig via `uv tool install ziglang`, not venv.

## Project Configuration (`project.yaml`)

Projects define settings in `project.yaml` at the project root:

```yaml
name: MyProject
hw_version: "1.0"
sw_version: "2.3"

build_settings:
  development:
    programmer: Pickit4
    processor: 18F16Q41
    defines:
      - DEVELOPMENT
      - SHELL_ENABLED
      - LOGGING_ENABLED
  
  release:
    programmer: Pickit4
    processor: 18F16Q41
    defines:
      - RELEASE
    skip_rules:
      - src/shellcommands/*
      - src/os/shell/*
```

### Development vs Release Profiles

| Profile | Purpose | Defines |
|---------|---------|---------|
| `development` | Debug builds with full features | `DEVELOPMENT`, `SHELL_ENABLED`, etc. |
| `release` | Production builds, minimal features | `RELEASE` only |

### How Defines Work

The `defines` list becomes `-D` compiler flags:

```python
# In xc8.py
defines = [
    f'__XC8_{env.standard.upper()}__',
    '_XC_H_',
    f'__PRODUCT_NAME__={project.name}',
    f'__PRODUCT_VERSION__={project.git_hash}',
    f'__BUILD_HOST__={project.build_host_literal}',
    f'__PROCESSOR__={env.processor}',
    *env.defines,  # ← from project.yaml
]
for symbol in defines:
    flag('-D', symbol)
```

Each `flag()` call describes one option. Legacy `xc8` needs `-DNAME` in
one argument; `xc8-cc` accepts `-D` and `NAME` separately. Pass raw paths
without shell quotes. Inspect `command.command` to see the exact argument
list passed to `subprocess`.

Use in C code:
```c
#ifdef SHELL_ENABLED
    shell_init();
#endif
```

### Skip Rules

Both profiles exclude sources using [project-relative globs](configure.md#skip-rules). `src/os/shell/*` matches direct children; `src/os/shell/**` includes nested files. Migrate any regex rules when updating the toolchain pin.

## Compiler Support

Set `build_settings.standard` for both builds, or override `standard` in
`development` or `release` (default `c89`). On PIC18 with XC8 2.45, both
`xc8` and `xc8-cc` select the legacy frontend for `c89` and Clang for `c99`.
`make release` passes `--STD` to `xc8`; `make compile` chooses `xc8` or
`xc8-cc` via `compiler: legacy` (default) or `compiler: clang`.

Compare sizes at matching precision: the `xc8` wrapper defaults to 32-bit
float and double, while `xc8-cc` defaults to 24 bits in C89 and 32 in C99
on that target. Check the map for library costs before blaming codegen:
C99 `_powf` alone occupied 8,842 bytes on the AT-200ProIIv2, even for
`pow(x, 2)`.

### Float Size (Legacy Compiler)

The legacy compiler supports configurable float and double sizes via `project.yaml`:

```yaml
development:
  float_size: 24    # 24 or 32
  double_size: 24    # 24 or 32
```

Defaults are 32-bit if not specified. This project uses **24-bit** to save flash space — the PIC18F16Q41 development build was hitting the 64KB code space limit. The 24-bit float libraries save ~2.6KB. 24-bit floats have ~3 decimal digits of precision (vs ~7 for 32-bit), adequate for SWR/ADC math.

```python
# In xc8.py
flag(f'--FLOAT={env.float_size}')
flag(f'--DOUBLE={env.double_size}')
```

## Code Generation

Codegen runs via [cog](https://nedbatchelder.com/code/cog/) before compilation.

**Key principle**: Project-specific codegen lives in the project, NOT in the toolchain.

```
project-root/
├── project.yaml          # Build configuration
├── cogfiles.txt          # List of files to process
├── pinmap.py            # Pin definitions (project-specific)
└── src/
    ├── pins.h           # Cog block generates GPIO declarations
    ├── pins.c           # Cog block generates init code
    └── backlight.c      # Cog block generates lookup tables
```

The toolchain provides helper modules in `cogscripts/codegen/`:
- `Enum` - Generate C enums from Python lists
- `Struct` - Generate C structs
- `Function` - Generate function declarations/definitions
- `pins` - Generate pin GPIO code from `pinmap.py`

See [codegen.md](codegen.md) for writing cog blocks.

## Virtual Environment

Uses `uv` for Python dependency management. Scripts run in the toolchain's virtual environment.

## Key Scripts

| Script | Purpose |
|--------|---------|
| `compile.py` | Orchestrates XC8 compilation |
| `project.py` | Loads/validates project.yaml |
| `skip.py` | Filters firmware sources for both profiles |
| `release.py` | Build release, rename hex |
| `upload.py` | Flash to device |
| `program.py` | Program release hex |
| `xc8.py` | Legacy compiler wrapper |
| `env.py` | Generate .vscode/c_cpp_properties.json |
| `xc8_cc.py` | `xc8-cc` driver wrapper for development builds |

## Static Analysis

Run `cppcheck` for static analysis:

```bash
make lint
```

The linter checks:
- C89 standard compliance
- All `#ifdef` configurations
- AVR8 platform (closest to PIC18)
- Unused functions, memory leaks, null pointers

Inline suppressions are supported:

```c
// cppcheck-suppress memoryLeak
buffer = malloc(256);  // Intentionally never freed
```

See [reports.md](reports.md) for post-build memory analysis.

## Further Documentation