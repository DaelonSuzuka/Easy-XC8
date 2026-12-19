from fnmatch import fnmatchcase

# Co-located host tests are built only by scripts/host_test.py (zig cc).
BUILTIN_SKIP_RULES = ['**/*_test.c']


def matches(path, pattern):
    # Both compiler drivers supply project-relative paths with '/' separators.
    # fnmatch alone would let '*' cross a directory boundary.
    if not pattern:
        return not path
    if pattern[0] == '**':
        return any(matches(path[i:], pattern[1:]) for i in range(len(path) + 1))
    return bool(path) and fnmatchcase(path[0], pattern[0]) and matches(path[1:], pattern[1:])


def apply_skip_rules(project, env, sources):
    project_rules = getattr(env, 'skip_rules', None) or []
    rules = [rule.split('/') for rule in BUILTIN_SKIP_RULES + project_rules]
    kept, skipped = [], []
    for source in sources:
        path = source.split('/')
        if any(matches(path, rule) for rule in rules):
            skipped.append(source)
        else:
            kept.append(source)

    with open(f'{project.build_dir}/skipped_files.txt', 'w') as out:
        out.write('\n'.join(skipped))

    return kept
