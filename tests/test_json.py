from pathlib import Path
from textwrap import dedent

import pytest

import arbol

JSON_PATH = Path(__file__).parent / "data" / "lhj_ddp.json"


def test_viz_from_json_path():
    expected_output = """
    LHJ_DDP
    ├── OB Record Type
    │   ├── SYSTEM
    │   │   └── OB_ALL
    │   └── UDF
    │       └── OB_[DISEASE]
    └── DI Record Type
        ├── SYSTEM
        │   ├── SYSTEM_TAB_EXPORT
        │   ├── LAB_TAB_EXPORT
        │   ├── DRUG_SUSCEPTIBILITY_EXTRACT
        │   └── CONTACTS_ALL
        └── UDF
            ├── [DISEASE]
            ├── [DISEASE]_CONTACTS
            └── CUDF_[DISEASE]
    """

    assert arbol.render(arbol.load_json(JSON_PATH)) == dedent(expected_output).strip()


def test_load_json_accepts_a_string_path():
    assert arbol.load_json(str(JSON_PATH)) == arbol.load_json(JSON_PATH)


def test_load_json_rejects_a_non_object_document(tmp_path):
    not_an_object = tmp_path / "list.json"
    not_an_object.write_text('["a", "b"]', encoding="utf-8")

    with pytest.raises(TypeError, match="expected a JSON object"):
        arbol.load_json(not_an_object)
