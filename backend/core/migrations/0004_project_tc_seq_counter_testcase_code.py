from django.db import migrations, models


def backfill_project_tc_codes(apps, schema_editor):
    """Cấp mã TC-xxx cố định cho dữ liệu cũ: đánh số riêng từng dự án theo thứ tự id."""
    Project = apps.get_model('core', 'Project')
    TestCase = apps.get_model('core', 'TestCase')

    project_ids = TestCase.objects.exclude(project_id__isnull=True).values_list('project_id', flat=True).distinct()
    for pid in project_ids:
        seq = 0
        for tc in TestCase.objects.filter(project_id=pid).order_by('id'):
            seq += 1
            TestCase.objects.filter(pk=tc.pk).update(project_seq=seq, code=f"TC-{seq:03d}")
        Project.objects.filter(pk=pid).update(tc_seq_counter=seq)


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0003_aigenerationjob_cancel_requested_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='project',
            name='tc_seq_counter',
            field=models.PositiveIntegerField(default=0, verbose_name='Bộ đếm mã kịch bản TC-xxx đã cấp trong dự án'),
        ),
        migrations.AddField(
            model_name='testcase',
            name='project_seq',
            field=models.PositiveIntegerField(default=0, verbose_name='Số thứ tự cố định trong dự án'),
        ),
        migrations.AddField(
            model_name='testcase',
            name='code',
            field=models.CharField(blank=True, default='', max_length=20, verbose_name='Mã kịch bản cố định theo dự án (TC-xxx)'),
        ),
        migrations.RunPython(backfill_project_tc_codes, noop_reverse),
        migrations.AddConstraint(
            model_name='testcase',
            constraint=models.UniqueConstraint(fields=('project', 'project_seq'), name='uniq_testcase_project_seq'),
        ),
    ]
