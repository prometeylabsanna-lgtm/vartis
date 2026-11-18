"""Перейменування старих транслітів на систему як у kryminalni-provadzhennia."""

from __future__ import annotations

ARTICLE_SLUGS = {
    'osint-dlya-biznesu': 'osint-dlia-biznesu',
    'zakhyst-komertsiynoyi-informatsiyi': 'zakhyst-komertsiinoi-informatsii',
    'sudova-istoriya-partnera': 'sudova-istoriia-partnera',
    'nadiynist-postachalnyka': 'nadiinist-postachalnyka',
}

CASE_SLUGS = {
    'nelehalni-pidakcyzni-tovary': 'nelehalni-pidaktsyzni-tovary',
    'rozsliduvannya-zbytkiv': 'rozsliduvannia-zbytkiv',
    'kryminalne-provadzhennya': 'kryminalne-provadzhennia',
}

SERVICE_SLUGS = {
    'zbir-ta-analiz-informatsiyi': 'zbir-ta-analiz-informatsii',
}


def rename_slugs(model, mapping: dict[str, str]) -> None:
    for old, new in mapping.items():
        if old == new:
            continue
        # only('pk'): викликається і зі старих міграцій — не читаємо колонки, яких ще може не бути.
        old_rows = model.objects.filter(slug=old).only('pk')
        if model.objects.filter(slug=new).exists():
            old_rows.delete()
            continue
        old_rows.update(slug=new)
