from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('app', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='BehaviorEvent',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('event_id', models.CharField(max_length=100, unique=True)),
                ('event_type', models.CharField(choices=[('search_query', 'Search Query'), ('view_item', 'View Item'), ('add_to_cart', 'Add To Cart'), ('remove_from_cart', 'Remove From Cart'), ('checkout_start', 'Checkout Start'), ('purchase_completed', 'Purchase Completed')], max_length=32)),
                ('event_time', models.DateTimeField()),
                ('user_id', models.IntegerField(blank=True, null=True)),
                ('session_id', models.CharField(db_index=True, max_length=100)),
                ('product_id', models.IntegerField(blank=True, null=True)),
                ('category_id', models.IntegerField(blank=True, null=True)),
                ('brand_id', models.IntegerField(blank=True, null=True)),
                ('query_text', models.CharField(blank=True, max_length=512)),
                ('weight', models.FloatField(default=1.0)),
                ('payload', models.JSONField(default=dict)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'db_table': 'behavior_event',
                'ordering': ['-event_time'],
                'indexes': [
                    models.Index(fields=['user_id', 'event_time'], name='behavior_ev_user_id_f457d8_idx'),
                    models.Index(fields=['session_id', 'event_time'], name='behavior_ev_session_d066f6_idx'),
                    models.Index(fields=['event_type', 'event_time'], name='behavior_ev_event_t_21f771_idx'),
                ],
            },
        ),
    ]
