"""Write the .pbix file: a zip with the report layout and a live connection to a model.

The file holds no data. It points at a semantic model that is already in the
Power BI service. The id of that model comes from the POWERBI_MODEL_ID
environment variable, so it is never stored in this repo.
"""

import json
import os
import re
import zipfile
from pathlib import Path

BASE_THEME = "CY26SU05"
BASE_THEME_FILE = Path(__file__).with_name(f"base_theme_{BASE_THEME}.json")

# Small parts that Power BI expects in every .pbix file.
VERSION = "1.28"
SETTINGS = {
    "Version": 4,
    "ReportSettings": {},
    "QueriesSettings": {
        "TypeDetectionEnabled": True,
        "RelationshipImportEnabled": True,
        "Version": "2.154.778.0",
    },
}
METADATA = {
    "Version": 5,
    "AutoCreatedRelationships": [],
    "CreatedFrom": "Cloud",
    "CreatedFromRelease": "2026.05",
}
CONTENT_TYPES = (
    '<?xml version="1.0" encoding="utf-8"?>'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="json" ContentType="" />'
    '<Override PartName="/Version" ContentType="" />'
    '<Override PartName="/Connections" ContentType="" />'
    '<Override PartName="/Settings" ContentType="application/json" />'
    '<Override PartName="/Metadata" ContentType="application/json" />'
    '<Override PartName="/Report/Layout" ContentType="" />'
    "</Types>"
)
# Power BI's own public sign-in client. It is the same for everyone.
POWER_BI_CLIENT = "929d0ec0-7a41-4b1e-bc7c-b754a28bddcc"


def model_id():
    """Read the semantic model id from the environment, or stop with a clear message."""
    value = os.environ.get("POWERBI_MODEL_ID", "").strip()
    if not re.fullmatch(r"[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", value):
        raise SystemExit(
            "Set POWERBI_MODEL_ID to the id of your semantic model. "
            "It is the part after /datasets/ in the model's web address."
        )
    return value


def connections(model):
    """Describe the live connection to the semantic model."""
    source = (
        "Data Source=pbiazure://api.powerbi.com;"
        f"Initial Catalog={model};"
        'Identity Provider="https://login.microsoftonline.com/common, '
        f'https://analysis.windows.net/powerbi/api, {POWER_BI_CLIENT}";'
        "Integrated Security=ClaimsToken"
    )
    return {
        "Version": 1,
        "Connections": [
            {
                "Name": "EntityDataSource",
                "ConnectionString": source,
                "ConnectionType": "pbiServiceLive",
                "PbiServiceModelId": None,
                "PbiModelVirtualServerName": "sobe_wowvirtualserver",
                "PbiModelDatabaseName": model,
            }
        ],
    }


def compact(value):
    return json.dumps(value, separators=(",", ":"))


def pack(layout, out, theme=None):
    """Write the report to `out`. `theme` is a (file name, theme dict) pair."""
    model = model_id()
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("Version", VERSION.encode("utf-16-le"))
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("Connections", json.dumps(connections(model)))
        z.writestr("Report/Layout", compact(layout).encode("utf-16-le"))
        z.writestr("Settings", compact(SETTINGS).encode("utf-16-le"))
        z.writestr("Metadata", compact(METADATA).encode("utf-16-le"))
        z.writestr(
            f"Report/StaticResources/SharedResources/BaseThemes/{BASE_THEME}.json",
            BASE_THEME_FILE.read_bytes(),
        )
        if theme:
            name, body = theme
            z.writestr(f"Report/StaticResources/RegisteredResources/{name}", json.dumps(body))
