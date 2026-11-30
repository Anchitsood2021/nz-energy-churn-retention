from typing import Any

SCHEMA = 'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/'

def literal(value: Any) -> dict:
    """Encode a formatting value as a semantic expression."""
    encoded = "'" + value.replace("'", "''") + "'" if isinstance(value, str) else str(value).lower() if isinstance(value, bool) else f"{value}D"
    return {"expr": {"Literal": {"Value": encoded}}}

def field(table: str, column: str, measure: bool = False) -> dict:
    """Reference a typed column or explicit measure."""
    return {"Measure" if measure else "Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": column}}

def projection(table: str, column: str, measure: bool = False) -> dict:
    """Bind one field well."""
    return {"field": field(table, column, measure), "queryRef": f"{table}.{column}", "nativeQueryRef": column}

def visual(name: str, kind: str, title: str, x: int, y: int, w: int, h: int, order: int, roles: dict) -> dict:
    """Create a keyboard-ordered visual with descriptive alternative text."""
    return {"$schema": SCHEMA + "visualContainer/2.4.0/schema.json", "name": name,
        "position": {"x": x, "y": y, "z": order, "width": w, "height": h, "tabOrder": order},
        "visual": {"visualType": kind, "query": {"queryState": {r: {"projections": p} for r, p in roles.items()}},
        "visualContainerObjects": {"title": [{"properties": {"show": literal(True), "text": literal(title), "fontSize": literal(12), "fontColor": {"solid": {"color": literal("#17324D")}}}}],
            "general": [{"properties": {"altText": literal(title + ". Synthetic customer data; retention value is a scenario. Show as a table is available.")}}]}}}

def categorical_filter(name: str, table: str, column: str, values: list) -> dict:
    """Use explicit in-list filters for geography and baseline year."""
    return {"name": name, "field": field(table, column), "type": "Categorical", "filter": {"Version": 2,
        "From": [{"Name": "s", "Entity": table, "Type": 0}], "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "s"}}, "Property": column}}],
            "Values": [[{"Literal": {"Value": "'" + v + "'" if isinstance(v, str) else str(v) + "L"}}] for v in values]}}}]}}
