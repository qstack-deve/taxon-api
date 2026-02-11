import resend
import os

resend.api_key = os.environ.get("RESEND_API_KEY")

def send_email(to: list, subject: str, html: str):
    """
    Sends an email using the Resend API.
    """
    # TODO: Replace example.com with your verified Resend domain
    # use resend verified domain
    params = {
        "from": "onboarding",
        "to": to,
        "subject": subject,
        "html": html,
    }
    try:
        email = resend.Emails.send(params)
        return email
    except Exception as e:
        print(f"Error sending email: {e}")
        return None
