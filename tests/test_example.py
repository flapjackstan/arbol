from textwrap import dedent

import arbol


def test_viz():
    example_dict = {
        "ROOT": "LHJ_DDP",
        "OB Record Type": {"SYSTEM": "OB_ALL", "UDF": "OB_[DISEASE]"},
        "DI Record Type": {
            "SYSTEM": [
                "SYSTEM_TAB_EXPORT",
                "LAB_TAB_EXPORT",
                "DRUG_SUSCEPTIBILITY_EXTRACT",
                "CONTACTS_ALL",
            ],
            "UDF": ["[DISEASE]", "[DISEASE]_CONTACTS", "CUDF_[DISEASE]"],
        },
    }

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

    assert arbol.render(example_dict) == dedent(expected_output).strip()
