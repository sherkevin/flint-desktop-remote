import django.db.models.deletion
import uuid
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('account_service', '0004_accountdevicestatus_allow_probe_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='accountdevicestatus',
            name='allow_workspace_listing',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='controllergrant',
            name='allow_workspace_listing',
            field=models.BooleanField(default=False),
        ),
        migrations.CreateModel(
            name='WorkspaceListing',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('expires_at', models.DateTimeField()),
                ('responded_at', models.DateTimeField(blank=True, null=True)),
                ('result', models.JSONField(blank=True, null=True)),
                ('device', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='account_service.accountdevicestatus')),
                ('grant', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='account_service.controllergrant')),
            ],
            options={
                'indexes': [models.Index(fields=['device', 'expires_at'], name='account_ser_device__bd5ca0_idx')],
            },
        ),
    ]
