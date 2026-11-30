"""Check PBIR loader contracts that permissive per-file JSON schemas miss."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


def validate_report_package(report: Path) -> dict[str, Any]:
    """Require a supported definition version and discoverable, linked report pages.

    definition.pbir's 4.0 connection-wrapper version is not the same version as
    definition/version.json. Microsoft's shipped PBIR sample uses 2.0.0 for the
    latter. Schema versionMetadata/1.0.0 checks only a numeric string pattern;
    passing that schema does not establish Desktop compatibility.
    This checks files only. Native Desktop loading remains user verification.
    """
    definition = report / 'definition'

    def read(path: Path) -> dict[str, Any]:
        if not path.is_file():
            raise ValueError(f'Missing PBIR file: {path}')
        return json.loads(path.read_text(encoding='utf-8-sig'))

    wrapper = read(report / 'definition.pbir')
    if int(wrapper['version'].split('.')[0]) < 4:
        raise ValueError('The enhanced report needs definition.pbir version 4.0 or later.')
    version = read(definition / 'version.json')['version']
    if version not in {'1.0.0', '2.0.0'}:
        raise ValueError(f'Unsupported PBIR definition version {version}; supported project baseline is 2.0.0. '
                         'Do not copy definition.pbir version 4.0 into definition/version.json.')
    read(definition / 'report.json')
    index = read(definition / 'pages/pages.json')
    order = index.get('pageOrder', [])
    if not order or len(order) != len(set(order)):
        raise ValueError('PBIR pageOrder must contain at least one page and no duplicates.')
    if index.get('activePageName') not in order:
        raise ValueError('The active page must resolve to a page in pageOrder.')
    folders = {p.parent.name for p in (definition / 'pages').glob('*/page.json')}
    if set(order) != folders:
        raise ValueError(f'Page index and discoverable page folders differ: {set(order) ^ folders}')
    visual_counts = {}
    visible_pages = []
    for name in order:
        if re.fullmatch(r'[A-Za-z0-9_-]+', name) is None:
            raise ValueError(f'Unsupported page folder name: {name}')
        page = read(definition / 'pages' / name / 'page.json')
        if page.get('name') != name:
            raise ValueError(f'Page name and folder differ: {name}')
        if page.get('visibility') != 'HiddenInViewMode':
            visible_pages.append(name)
        visuals = list((definition / 'pages' / name / 'visuals').glob('*/visual.json'))
        for path in visuals:
            visual = read(path)
            if re.fullmatch(r'[A-Za-z0-9_-]+', path.parent.name) is None or visual.get('name') != path.parent.name:
                raise ValueError(f'Invalid visual folder/name reference: {path}')
        visual_counts[name] = len(visuals)
    if not visible_pages or index['activePageName'] not in visible_pages:
        raise ValueError('The report needs a visible active page.')
    return {'definition_version':version, 'wrapper_version':wrapper['version'], 'pages':order,
            'visible_pages':visible_pages, 'visuals_by_page':visual_counts, 'visual_count':sum(visual_counts.values()),
            'native_desktop_status':'USER-VERIFIED — pending reopen after repair'}
