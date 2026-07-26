import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.core.config import settings
from app.core.logger import logger

class EmailService:
    @staticmethod
    def send_otp_email(recipient_email: str, otp: str) -> None:
        """
        Sends an OTP code email to a user for password reset.
        Raises exception on failure so it can be handled by API caller.
        """
        logger.info(f"Preparing to send OTP email to {recipient_email}...")
        
        # Build message
        msg = MIMEMultipart()
        msg["From"] = settings.SMTP_FROM_EMAIL
        msg["To"] = recipient_email
        msg["Subject"] = "AquaMind AI - Password Reset OTP Code"
        
        body = f"""
        <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333333;">
                <h2>Password Reset Request</h2>
                <p>Hello,</p>
                <p>We received a request to reset your password for your AquaMind AI account.</p>
                <p>Your one-time verification code (OTP) is:</p>
                <div style="font-size: 24px; font-weight: bold; background-color: #f5f5f5; padding: 15px; text-align: center; border-radius: 4px; margin: 20px 0; letter-spacing: 2px;">
                    {otp}
                </div>
                <p>This code will expire in 10 minutes. If you did not request this reset, please ignore this email.</p>
                <br>
                <p>Best regards,<br>AquaMind AI Team</p>
            </body>
        </html>
        """
        msg.attach(MIMEText(body, "html"))
        
        try:
            logger.info(f"Connecting to SMTP server at {settings.SMTP_HOST}:{settings.SMTP_PORT}...")
            # We support both standard SMTP and SMTP-over-SSL depending on the port
            if settings.SMTP_PORT == 465:
                server = smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10)
            else:
                server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10)
                server.starttls()  # Upgrade connection to secure TLS
                
            logger.info("Logging in to SMTP server...")
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            
            logger.info("Sending message...")
            server.sendmail(settings.SMTP_FROM_EMAIL, recipient_email, msg.as_string())
            server.quit()
            logger.info(f"OTP email successfully sent to {recipient_email}")
        except Exception as e:
            logger.error(f"SMTP connection or send failure to {recipient_email}: {e}")
            raise e

email_service = EmailService()
