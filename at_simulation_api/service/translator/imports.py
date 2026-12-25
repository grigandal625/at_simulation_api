from typing import List

from at_simulation_api.repository.editor.imports.models.models import ImportDB

TEMPLATE_IMPORTS = [
    '"encoding/json"',
    '"fmt"',
    '"math"',
    'randv2 "math/rand/v2"',
    '"sync"',
    '"time"',
]

_TEMPLATE_IMPORT_PATHS = {
    "encoding/json",
    "fmt",
    "math",
    "math/rand/v2",
    "sync",
    "time",
}


def trnsl_imports(imports: List[ImportDB]) -> List[str]:
    rendered = list(TEMPLATE_IMPORTS)
    seen_paths = set(_TEMPLATE_IMPORT_PATHS)

    for imp in imports:
        if imp.name in seen_paths:
            continue
        seen_paths.add(imp.name)

        alias = next((pkg.alias for pkg in imp.packages if pkg.alias), None)
        if alias:
            rendered.append(f'{alias} "{imp.name}"')
        else:
            rendered.append(f'"{imp.name}"')

    return rendered
