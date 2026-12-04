import django.db.models.deletion
import uuid
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('account_service', '0003_controllergrant'),
    ]

    operations = [
        migrations.AddField(
            model_name='accountdevicestatus',
            name='allow_probe',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='controllergrant',
            name='allow_probe',
            field=models.BooleanField(default=False),
        ),
        migrations.CreateModel(
            name='PresenceProbe',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('expires_at', models.DateTimeField()),
                ('responded_at', models.DateTimeField(blank=True, null=True)),
                ('device', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='account_service.accountdevicestatus')),
                ('grant', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='account_service.controllergrant')),
            ],
            options={
                'indexes': [models.Index(fields=['device', 'expires_at'], name='account_ser_device__70b710_idx')],
            },
        ),
    ]
