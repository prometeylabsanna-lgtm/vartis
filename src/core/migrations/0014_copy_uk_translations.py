from django.db import migrations


def copy_default_language(apps, schema_editor):
    """Те саме, що update_translation_fields, але на історичних моделях.

    Команда працює з поточними моделями й падає на чистій БД, щойно
    в перекладні моделі додаються нові поля в пізніших міграціях.
    Тут копіюємо лише ті поля, що існують на момент цієї міграції.
    """
    from django.db.models import F, JSONField, ManyToManyField, Q
    from modeltranslation.settings import DEFAULT_LANGUAGE
    from modeltranslation.translator import translator
    from modeltranslation.utils import build_localized_fieldname

    lang = DEFAULT_LANGUAGE.replace('-', '_')
    for model in translator.get_registered_models(abstract=False):
        if model._meta.proxy or not model._meta.managed:
            continue
        try:
            historical = apps.get_model(model._meta.app_label, model._meta.model_name)
        except LookupError:
            continue
        existing = {f.name for f in historical._meta.get_fields()}
        opts = translator.get_options_for_model(model)
        for field_name in opts.all_fields.keys():
            localized = build_localized_fieldname(field_name, lang)
            if field_name not in existing or localized not in existing:
                continue
            field = historical._meta.get_field(field_name)
            if isinstance(field, (ManyToManyField, JSONField)):
                continue
            q = Q(**{f'{localized}__isnull': True})
            if field.empty_strings_allowed:
                q |= Q(**{localized: ''})
            historical._default_manager.filter(q).update(**{localized: F(field_name)})


class Migration(migrations.Migration):
    dependencies = [
        ('core', '0013_en_locale'),
        ('pages', '0013_en_locale'),
        ('blog', '0005_en_locale'),
        ('leads', '0003_en_locale'),
    ]

    operations = [
        migrations.RunPython(copy_default_language, migrations.RunPython.noop),
    ]
