import subprocess
from pathlib import Path

from skip import apply_skip_rules


class Xc8:
    def __init__(self, project, env, sources):
        self.command = ['xc8']

        def flag(*parts):
            # Legacy xc8 rejects a separate argument for -O, -D and -I.
            self.command.append(''.join(parts))

        flag(f'--CHIP={env.processor}')  # specify the processor
        flag('-O', f'{project.build_dir}/{project.name}')  # location of final results
        flag(f'--OBJDIR={project.obj_dir}')  # intermediate file directory

        flag('-M')  # generate map file
        flag('--ASMLIST')  # list assembly files

        flag('--STACK=hybrid:auto:auto:auto')  # specify stack parameters
        flag('--FILL=0xffff')  # fill empty space in the hexfile with a pattern
        flag(f'--FLOAT={env.float_size}')  # float size from project.yaml
        flag(f'--DOUBLE={env.double_size}')  # double size from project.yaml
        flag('--TIME')  # display compiler profiling information

        flag(f'--STD={env.standard}')

        # flag("--WARN=-9")
        # flag("--MSGDISABLE=373:off")  # implicit signed -> unsigned conversion
        # flag("--MSGDISABLE=752:off")  # conversion to shorter data type
        # flag("--MSGDISABLE=520:off")  # function is never called
        # flag("--MSGDISABLE=362:off")  # redundant &

        flag('-q')  # suppress the play-by-play of the compiler output

        # symbol definitions
        defines = [
            f'__XC8_{env.standard.upper()}__',
            '_XC_H_',  # silence the header file warning telling me to include xc.h
            f'__PRODUCT_NAME__={project.name}',
            f'__PRODUCT_VERSION__={project.git_hash}',
            f'__BUILD_HOST__={project.build_host_literal}',
            f'__PROCESSOR__={env.processor}',
            *env.defines,
        ]
        for symbol in defines:
            flag('-D', symbol)

        # include paths
        includes = [
            project.src_dir,
            *[d.as_posix() for d in Path(project.src_dir).rglob('*') if d.is_dir()],
        ]
        for path in includes:
            flag('-I', path)

        # add source files
        sources = apply_skip_rules(project, env, sources)
        for s in sources:
            flag(s)

    def run(self):
        return subprocess.call(self.command)
