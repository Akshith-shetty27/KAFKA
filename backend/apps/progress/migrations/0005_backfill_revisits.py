"""Give questions solved before revisits existed a schedule: due three days after they were completed."""

from datetime import timedelta

from django.db import migrations


def backfill(apps, schema_editor):
    QuestionProgress = apps.get_model("progress", "QuestionProgress")
    Revisit = apps.get_model("progress", "Revisit")
    done = QuestionProgress.objects.filter(
        status="completed", completed_at__isnull=False, question__question_type__in=["coding", "concept"]
    )
    existing = set(Revisit.objects.values_list("user_id", "question_id"))
    Revisit.objects.bulk_create(
        [
            Revisit(user_id=p.user_id, question_id=p.question_id, stage=0, due_on=p.completed_at.date() + timedelta(days=3))
            for p in done
            if (p.user_id, p.question_id) not in existing
        ],
        ignore_conflicts=True,
    )


class Migration(migrations.Migration):
    dependencies = [("progress", "0004_revisits")]
    operations = [migrations.RunPython(backfill, migrations.RunPython.noop)]
