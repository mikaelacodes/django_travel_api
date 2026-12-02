import django.core.validators
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('itineraries', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Budget',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('accommodation_budget', models.DecimalField(decimal_places=2, default=0, max_digits=10)),
                ('activities_budget', models.DecimalField(decimal_places=2, default=0, max_digits=10)),
                ('food_budget', models.DecimalField(decimal_places=2, default=0, max_digits=10)),
                ('transport_budget', models.DecimalField(decimal_places=2, default=0, max_digits=10)),
                ('shopping_budget', models.DecimalField(decimal_places=2, default=0, max_digits=10)),
                ('miscellaneous_budget', models.DecimalField(decimal_places=2, default=0, max_digits=10)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('itinerary', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='budget_detail', to='itineraries.itinerary')),
            ],
        ),
        migrations.CreateModel(
            name='Expense',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('category', models.CharField(choices=[('accommodation', 'Accommodation'), ('activities', 'Activities'), ('food', 'Food'), ('transport', 'Transport'), ('shopping', 'Shopping'), ('miscellaneous', 'Miscellaneous')], help_text='Expense category.', max_length=20)),
                ('description', models.CharField(max_length=200)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=10, validators=[django.core.validators.MinValueValidator(0)])),
                ('date', models.DateField()),
                ('receipt', models.ImageField(blank=True, null=True, upload_to='receipts/')),
                ('notes', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('itinerary', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='expenses', to='itineraries.itinerary')),
            ],
            options={
                'ordering': ['-date'],
                'indexes': [models.Index(fields=['itinerary', 'category'], name='budgets_exp_itinera_e94028_idx')],
            },
        ),
    ]
