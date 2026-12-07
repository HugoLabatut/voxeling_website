from unittest.mock import patch

from django.test import SimpleTestCase
from django.urls import reverse

from .forms import ClientContactForm


class PageTests(SimpleTestCase):
    def test_public_pages_are_available(self):
        for view_name in ("index", "contact", "success", "legal", "privacy", "plan"):
            with self.subTest(view_name=view_name):
                response = self.client.get(reverse(view_name))

                self.assertEqual(response.status_code, 200)


class ContactFormTests(SimpleTestCase):
    def test_valid_form_accepts_required_and_optional_fields(self):
        form = ClientContactForm(
            data={
                "name": "Dupont",
                "firstname": "Camille",
                "email": "camille@example.com",
                "telephone": "0612345678",
                "company": "Exemple SAS",
                "message": "Je souhaite en savoir plus sur vos prestations.",
            }
        )

        self.assertTrue(form.is_valid())

    def test_valid_form_accepts_empty_optional_fields(self):
        form = ClientContactForm(
            data={
                "name": "Dupont",
                "firstname": "Camille",
                "email": "camille@example.com",
                "telephone": "",
                "company": "",
                "message": "Je souhaite en savoir plus sur vos prestations.",
            }
        )

        self.assertTrue(form.is_valid())

    def test_invalid_form_requires_name_firstname_email_and_message(self):
        form = ClientContactForm(data={})

        self.assertFalse(form.is_valid())
        self.assertEqual(
            set(form.errors),
            {"name", "firstname", "email", "message"},
        )

    def test_invalid_form_rejects_bad_email(self):
        form = ClientContactForm(
            data={
                "name": "Dupont",
                "firstname": "Camille",
                "email": "not-an-email",
                "telephone": "",
                "company": "",
                "message": "Bonjour",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)

    def test_invalid_form_rejects_too_long_phone_number(self):
        form = ClientContactForm(
            data={
                "name": "Dupont",
                "firstname": "Camille",
                "email": "camille@example.com",
                "telephone": "06123456789",
                "company": "",
                "message": "Bonjour",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("telephone", form.errors)


class ContactViewTests(SimpleTestCase):
    def test_get_contact_page_displays_form(self):
        response = self.client.get(reverse("contact"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "voxeling_main/contact.html")
        self.assertContains(response, 'name="name"', html=False)
        self.assertContains(response, 'name="firstname"', html=False)
        self.assertContains(response, 'name="email"', html=False)
        self.assertContains(response, 'name="telephone"', html=False)
        self.assertContains(response, 'name="company"', html=False)
        self.assertContains(response, 'name="message"', html=False)

    def test_invalid_submission_returns_form_errors(self):
        response = self.client.post(reverse("contact"), data={})

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "voxeling_main/contact.html")
        self.assertIn("form", response.context)
        self.assertTrue(response.context["form"].errors)

    @patch("voxeling_main.views.EmailMessage")
    def test_valid_submission_sends_email_and_redirects_to_success(self, email_message):
        email_instance = email_message.return_value

        response = self.client.post(
            reverse("contact"),
            data={
                "name": "Dupont",
                "firstname": "Camille",
                "email": "camille@example.com",
                "telephone": "0612345678",
                "company": "Exemple SAS",
                "message": "Je souhaite en savoir plus sur vos prestations.",
            },
        )

        self.assertRedirects(response, reverse("success"))
        email_message.assert_called_once()
        email_instance.send.assert_called_once_with(fail_silently=False)

        mail_arguments = email_message.call_args.kwargs
        self.assertEqual(
            mail_arguments["subject"],
            "Nouveau message de contact = Dupont Camille",
        )
        self.assertIn("camille@example.com", mail_arguments["body"])
        self.assertIn("0612345678", mail_arguments["body"])
        self.assertIn("Exemple SAS", mail_arguments["body"])
        self.assertEqual(mail_arguments["reply_to"], ["camille@example.com"])
