from django.db import migrations, models
import django.db.models.deletion


def backfill_ticket_user(apps, schema_editor):
    Ticket = apps.get_model("crm_app", "Ticket")
    Customer = apps.get_model("crm_app", "Customer")
    User = apps.get_model("auth", "User")

    # Create a safe fallback user for old/orphan tickets
    orphan_user, _ = User.objects.get_or_create(
        username="ticket_orphan",
        defaults={
            "is_active": False,
            "is_staff": False,
            "is_superuser": False,
            "email": "",
        },
    )

    # If created now, ensure it cannot be used to login
    try:
        orphan_user.set_unusable_password()
        orphan_user.save()
    except Exception:
        pass

    # Backfill: user = customer.user when possible
    for t in Ticket.objects.select_related("customer").all():
        if getattr(t, "user_id", None):
            continue

        cust = t.customer
        if cust and getattr(cust, "user_id", None):
            t.user_id = cust.user_id
        else:
            t.user_id = orphan_user.id

        t.save(update_fields=["user"])


class Migration(migrations.Migration):

    dependencies = [
        ("crm_app", "0007_ticket"),
    ]

    operations = [
        # 1) Make customer nullable + SET_NULL (matches new models.py)
        migrations.AlterField(
            model_name="ticket",
            name="customer",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="tickets",
                to="crm_app.customer",
            ),
        ),

        # 2) Add user as nullable first (no default prompt)
        migrations.AddField(
            model_name="ticket",
            name="user",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="tickets",
                to="auth.user",
            ),
        ),

        # 3) Backfill user
        migrations.RunPython(backfill_ticket_user, migrations.RunPython.noop),

        # 4) Now make user required
        migrations.AlterField(
            model_name="ticket",
            name="user",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="tickets",
                to="auth.user",
            ),
        ),
    ]
