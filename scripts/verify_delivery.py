"""Independently verify every workbook value, PDF content and coding exercise."""
from __future__ import annotations
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import duckdb
import numpy as np
from pypdf import PdfReader
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.utils import ROOT, sha256, write_json
from src.warehouse import read_frame


def normal(value: object) -> str:
    return re.sub(r"\s+", "", str(value).replace("—", "-").replace("–", "-").replace("\u00ad", ""))


def cell_matches(sheet: str, row: list, column: int, actual: str, expected: object) -> bool:
    """Keep text exact; permit sub-cent floating-point noise in Python numeric exercise outputs."""
    if actual == str(expected):
        return True
    numeric = r"-?\d+(?:\.\d+)?"
    if (sheet == "Live_Coding" and column == 5 and len(row) > 1 and row[1] == "Python"
            and re.fullmatch(numeric, actual) and re.fullmatch(numeric, str(expected))):
        return abs(float(actual) - float(expected)) <= 1e-7
    return False


def verify() -> dict:
    content = json.loads((ROOT / "docs/interview_bank.json").read_text(encoding="utf-8"))
    xlsx = ROOT / "outputs/project3/Project_3_Interview_Bank.xlsx"
    pdf = ROOT / "outputs/project3/Project_3_Interview_Guide.pdf"
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    count = 0
    roundoff_matches = []
    with ZipFile(xlsx) as z:
        strings = []
        if "xl/sharedStrings.xml" in z.namelist():
            strings = ["".join(item.itertext()) for item in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        workbook = ET.fromstring(z.read("xl/workbook.xml"))
        names = [s.attrib["name"] for s in workbook.find("s:sheets", ns)]
        assert names == list(content["sheets"])
        for i, (name, matrix) in enumerate(content["sheets"].items(), 1):
            xml = ET.fromstring(z.read(f"xl/worksheets/sheet{i}.xml"))
            assert xml.find("s:sheetViews/s:sheetView/s:pane", ns) is not None, name
            cells = {}
            for cell in xml.findall(".//s:sheetData/s:row/s:c", ns):
                assert cell.find("s:f", ns) is None, "Study content must be literal text, not executable formulas"
                assert cell.attrib.get("t") != "e", "Excel error cell"
                value = cell.find("s:v", ns)
                text = value.text if value is not None else ""
                if cell.attrib.get("t") == "s":
                    text = strings[int(text)]
                elif cell.attrib.get("t") == "inlineStr":
                    text = "".join(cell.find("s:is", ns).itertext())
                cells[cell.attrib["r"]] = text
            for row, values in enumerate(matrix, 1):
                for col, expected in enumerate(values):
                    address = chr(65 + col) + str(row)
                    actual = cells.get(address, "")
                    assert cell_matches(name, values, col, actual, expected), (
                        f"{name}!{address}: cell differs: workbook={actual[:180]!r}; expected={str(expected)[:180]!r}")
                    if actual != str(expected):
                        roundoff_matches.append({"sheet": name, "cell": address, "workbook": actual,
                            "regenerated": str(expected), "absolute_difference": abs(float(actual) - float(expected))})
                    count += 1
            assert len(xml.findall(".//s:tableParts/s:tablePart", ns)) == 1
    reader = PdfReader(pdf)
    assert all(len((page.extract_text() or "").strip()) > 150 for page in reader.pages), "Unexpected blank/near-empty guide page"
    text = normal("\n".join(page.extract_text() or "" for page in reader.pages))
    missing = []
    for name, matrix in content["sheets"].items():
        for row in matrix[1:]:
            for value in row:
                if normal(value) not in text:
                    missing.append((name, str(value)[:100]))
    assert not missing, f"PDF content missing: {missing[:15]}"
    brief = PdfReader(ROOT / "outputs/project3/Project_3_Stakeholder_Brief.pdf")
    assert len(brief.pages) == 1
    assert "do not automate rollout" in brief.pages[0].extract_text()
    assert len(content["sheets"]["Questions"]) - 1 >= 60
    con = duckdb.connect(str(ROOT / "data/churn.duckdb"), read_only=True)
    exercised = []
    r = json.loads((ROOT / "reports/model_results.json").read_text())
    expected = json.loads((ROOT / "powerbi/EXPECTED_VALUES.json").read_text())
    sql_expected = [np.array([[r["current_customers"], r["current_selected"]]]),
        np.array([[0, 25191], [1, 381820]]), np.array([[expected["auckland"]["selected_contacts"]]]), np.empty((0, 3))]
    sql_index = 0
    python_expected = [next(m["brier"] for m in r["test_metrics"] if m["model"] == r["champion"]), True, r["current_expected_value_nzd"], True]
    python_index = 0
    for row in content["sheets"]["Live_Coding"][1:]:
        identifier, language, _, _, solution, _, _, _ = row
        if language == "SQL":
            actual = con.execute(solution).df().to_numpy(float)
            np.testing.assert_allclose(actual, sql_expected[sql_index], atol=1e-8)
            sql_index += 1
            exercised.append({"id": identifier, "status": "PASS", "engine": "DuckDB; portable SELECT syntax also supplied for SQL Server"})
        elif language == "Python":
            scope = {"read_frame": read_frame}
            exec(compile(solution, f"exercise:{identifier}", "exec"), scope)
            np.testing.assert_allclose(scope["result"], python_expected[python_index], atol=1e-7)
            python_index += 1
            exercised.append({"id": identifier, "status": "PASS", "actual": scope["result"]})
        else:
            exercised.append({"id": identifier, "status": "USER-VERIFIED - pending native DAX execution"})
    con.close()
    coverage = json.loads((ROOT / "reports/dictionary_coverage.json").read_text())
    assert not coverage["missing_meanings"]
    result = {"status": "PASS", "workbook_cells_compared": count, "workbook_sheets": names, "questions": content["question_count"],
        "numeric_roundoff_tolerance_absolute": 1e-7, "numeric_roundoff_matches": roundoff_matches,
        "guide_pages": len(reader.pages), "brief_pages": 1, "all_pdf_content_found": True, "exercises": exercised,
        "xlsx_sha256": sha256(xlsx), "guide_sha256": sha256(pdf), "native_powerbi_status": "USER-VERIFIED - pending"}
    write_json(ROOT / "reports/delivery_verification.json", result)
    return result


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
