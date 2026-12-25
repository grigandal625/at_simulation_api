import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from at_simulation_api.repository.editor.function.models.models import (
    FunctionDB,
    FunctionParameterDB,
)
from at_simulation_api.repository.editor.imports.models.models import ImportDB, PackageDB
from at_simulation_api.repository.editor.resource.models.models import (
    ResourceAttributeDB,
    ResourceDB,
    ResourceTypeAttributeDB,
    ResourceTypeDB,
)
from at_simulation_api.repository.editor.template.models.models import (
    IrregularEventBodyDB,
    IrregularEventDB,
    IrregularEventGeneratorDB,
    RelevantResourceDB,
    TemplateMetaDB,
    TemplateTypeEnum,
    TemplateUsageArgumentDB,
    TemplateUsageDB,
)
from at_simulation_api.repository.model.models.models import ModelMetaDB
from at_simulation_api.service.editor.template.models.models import Templates
from at_simulation_api.service.model.models.models import Model
from at_simulation_api.service.model.service import ModelService
from at_simulation_api.service.translator.main import trnsl_model


def _model(
    imports=None,
    generator_type: str = "PRECISE",
    function_body: str = "return x + rand.Intn(10) + 1",
) -> Model:
    resource_type = ResourceTypeDB(
        id=1,
        name="Test",
        type="CONSTANT",
        model_id=1,
        attributes=[
            ResourceTypeAttributeDB(
                id=1,
                name="param",
                type="INT",
                default_value=0,
                resource_type_id=1,
            )
        ],
    )
    resource = ResourceDB(
        id=1,
        name="TST",
        to_be_traced=True,
        attributes=[
            ResourceAttributeDB(id=1, rta_id=1, resource_id=1, value=0)
        ],
        model_id=1,
        resource_type_id=1,
    )
    irregular_event = IrregularEventDB(
        meta=TemplateMetaDB(
            id=1,
            name="Add",
            type=TemplateTypeEnum.IRREGULAR_EVENT,
            rel_resources=[
                RelevantResourceDB(
                    id=1, name="CurTest", template_id=1, resource_type_id=1
                )
            ],
            model_id=1,
        ),
        generator=IrregularEventGeneratorDB(
            type=generator_type, value=1, dispersion=0, template_id=1
        ),
        body=IrregularEventBodyDB(
            body="CurTest.param = inc_rnd(CurTest.param)", template_id=1
        ),
    )
    function = FunctionDB(
        id=1,
        name="inc_rnd",
        ret_type="int",
        body=function_body,
        model_id=1,
        params=[FunctionParameterDB(id=1, name="x", type="int", function_id=1)],
    )
    template_usage = TemplateUsageDB(
        id=1,
        name="ADD",
        template_id=1,
        arguments=[
            TemplateUsageArgumentDB(
                id=1, relevant_resource_id=1, template_usage_id=1, resource_id=1
            )
        ],
        model_id=1,
    )
    return Model(
        meta=ModelMetaDB(id=1, name="Test2", user_id=1),
        resource_types=[resource_type],
        resources=[resource],
        irregular_events=[irregular_event],
        operations=[],
        rules=[],
        template_usages=[template_usage],
        functions=[function],
        imports=imports or [],
    )


def _math_rand_import() -> ImportDB:
    return ImportDB(
        id=1,
        name="math/rand",
        version=None,
        model_id=1,
        packages=[PackageDB(id=1, name="rand", alias=None, import_id=1)],
    )


def _import_block(rendered: str) -> str:
    return rendered.split("import (", 1)[1].split(")", 1)[0]


class TranslatorImportsTest(unittest.TestCase):
    def test_model_import_is_rendered_in_import_block(self):
        rendered = trnsl_model(_model(imports=[_math_rand_import()]))
        import_lines = [line.strip() for line in _import_block(rendered).splitlines()]

        self.assertIn('"math/rand"', import_lines)

    def test_aliased_package_renders_alias_before_path(self):
        imp = ImportDB(
            id=2,
            name="github.com/acme/mathx",
            version=None,
            model_id=1,
            packages=[
                PackageDB(id=2, name="mathx", alias="mx", import_id=2)
            ],
        )
        rendered = trnsl_model(_model(imports=[imp]))
        import_lines = [line.strip() for line in _import_block(rendered).splitlines()]

        self.assertIn('mx "github.com/acme/mathx"', import_lines)

    def test_template_random_import_is_aliased_and_event_uses_alias(self):
        rendered = trnsl_model(
            _model(imports=[_math_rand_import()], generator_type="NORMAL")
        )
        import_lines = [line.strip() for line in _import_block(rendered).splitlines()]

        self.assertIn('randv2 "math/rand/v2"', import_lines)
        self.assertEqual(
            import_lines.count('"math/rand"'), 1
        )
        self.assertEqual(import_lines.count('"math/rand/v2"'), 0)
        self.assertIn("randv2.Float64()", rendered)
        self.assertIn("rand.Intn(10)", rendered)

    def test_model_import_with_template_path_is_not_duplicated(self):
        imp = ImportDB(
            id=3,
            name="math/rand/v2",
            version=None,
            model_id=1,
            packages=[PackageDB(id=3, name="rand", alias=None, import_id=3)],
        )
        rendered = trnsl_model(_model(imports=[imp]))
        import_lines = [line.strip() for line in _import_block(rendered).splitlines()]

        matching = [line for line in import_lines if '"math/rand/v2"' in line]
        self.assertEqual(matching, ['randv2 "math/rand/v2"'])

    def test_model_without_imports_keeps_template_imports(self):
        rendered = trnsl_model(_model())
        import_lines = [line.strip() for line in _import_block(rendered).splitlines()]

        self.assertIn('randv2 "math/rand/v2"', import_lines)

    def test_model_service_get_model_includes_imports(self):
        class _ModelRepository:
            def get_model_meta(self, model_id):
                return ModelMetaDB(id=model_id, name="Test2", user_id=1)

        class _ResourceService:
            def get_resource_types(self, model_id):
                return []

            def get_resources(self, model_id):
                return []

        class _TemplateService:
            def get_templates(self, model_id):
                return Templates(irregular_events=[], operations=[], rules=[])

            def get_template_usages(self, model_id):
                return []

        class _FunctionService:
            def get_functions(self, model_id):
                return []

        class _ImportService:
            def get_imports(self, model_id):
                return [_math_rand_import()]

        service = ModelService(
            _ModelRepository(),
            _ResourceService(),
            _TemplateService(),
            _FunctionService(),
            _ImportService(),
        )

        model = service.get_model(1, 1)

        self.assertEqual([imp.name for imp in model.imports], ["math/rand"])

    @unittest.skipUnless(shutil.which("go"), "go toolchain is not available")
    def test_rendered_model_with_math_rand_import_builds_with_go(self):
        rendered = trnsl_model(
            _model(imports=[_math_rand_import()], generator_type="NORMAL")
        )
        with tempfile.TemporaryDirectory() as tmp_dir:
            go_file = Path(tmp_dir) / "model.go"
            binary = Path(tmp_dir) / "model"
            go_file.write_text(rendered)
            result = subprocess.run(
                ["go", "build", "-o", str(binary), str(go_file)],
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(
                result.returncode,
                0,
                msg=result.stdout + result.stderr,
            )


if __name__ == "__main__":
    unittest.main()
