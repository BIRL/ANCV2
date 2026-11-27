import asyncio
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
import json
import logging
import traceback as tb
from typing import List, Any, Dict
import datetime

from STEP_08_Create_Network.schemas.create_network_parameters_req_schema import NetworkFormRequest
from Emails.services.env_utils import (
    get_admin_emails,
    get_deployment_environment,
    get_public_client_url,
)

# Configure logger
logger = logging.getLogger(__name__)

# Load environment variables when module is imported
load_dotenv()

class EmailService:
    # Static class variables initialized with environment variables
    smtp_host = os.getenv('SMTP_HOST')
    smtp_port = int(os.getenv('SMTP_PORT'))
    smtp_username = os.getenv('SMTP_USERNAME')
    smtp_password = os.getenv('SMTP_PASSWORD')
    from_email = os.getenv('SMTP_FROM_EMAIL')
    website_url = get_public_client_url()

    @classmethod
    def get_base_styles(cls):
        """Returns the base styles used across all emails"""
        try:
            return {
                'body': 'font-family: \'Segoe UI\', Arial, sans-serif; line-height: 1.6; color: #2d3748; max-width: 600px; margin: 0 auto; background-color: #ffffff;',
                'container': 'padding: 20px;',
                'heading': 'color: #1a365d; margin: 20px 0;',
                'box': 'background-color: #f7fafc; padding: 15px; border-radius: 8px; margin: 20px 0; border: 1px solid #e2e8f0;',
                'button': 'display: inline-block; background-color: #1a365d; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; font-weight: 500;',
                'text': 'color: #2d3748;',
                'secondary_text': 'color: #4a5568;'
            }
        except Exception as e:
            logger.error(f"Error in get_base_styles: {str(e)}")
            raise

    @classmethod
    def get_email_header(cls):
        """Returns the standard header HTML for all emails"""
        try:
            styles = cls.get_base_styles()
            return f"""
            <div style="text-align: center; padding: 20px; background-color: #ffffff; border-bottom: 2px solid #eaeaea;">
                <a href="https://autonetcan.lums.edu.pk/" style="text-decoration: none;">
                    <svg version="1.0" xmlns="http://www.w3.org/2000/svg" width="60" height="60" viewBox="0 0 512.000000 512.000000" preserveAspectRatio="xMidYMid meet" style="margin-bottom: 10px;">
                        <g transform="translate(0.000000,512.000000) scale(0.100000,-0.100000)" fill="#1a365d" stroke="none">
                            <path d="M1140 4784 c-108 -23 -222 -86 -305 -168 -203 -201 -250 -487 -123 -746 73 -148 220 -271 383 -323 101 -32 260 -31 368 2 67 21 80 22 92 10 7 -8 122 -149 254 -314 l240 -300 -22 -35 c-125 -206 -140 -419 -44 -622 66 -138 169 -242 305 -305 341 -159 738 4 870 358 l20 54 342 0 342 0 21 -55 c67 -182 234 -337 425 -394 238 -70 530 27 679 227 150 202 172 447 62 675 -83 172 -254 301 -448 339 -145 29 -322 -2 -447 -79 -117 -71 -225 -199 -269 -320 l-23 -63 -342 0 -342 0 -24 63 c-96 256 -356 426 -629 409 -52 -3 -118 -15 -158 -28 -59 -19 -70 -20 -82 -8 -7 8 -122 149 -254 314 l-240 300 22 35 c77 127 102 215 102 360 0 83 -5 120 -23 175 -108 324 -425 510 -752 439z m271 -336 c201 -92 249 -357 94 -513 -60 -59 -135 -89 -225 -90 -66 0 -85 5 -142 33 -73 36 -115 80 -149 158 -93 210 71 452 301 441 44 -2 83 -11 121 -29z m1280 -1600 c201 -92 249 -357 94 -511 -64 -62 -137 -92 -225 -92 -66 0 -85 5 -142 33 -73 36 -115 80 -149 158 -93 210 71 452 301 441 44 -2 83 -11 121 -29z m1920 0 c201 -92 249 -357 94 -513 -60 -59 -135 -89 -225 -90 -66 0 -85 5 -142 33 -73 36 -115 80 -149 158 -93 210 71 452 301 441 44 -2 83 -11 121 -29z"/>
                            <path d="M3260 4464 c-227 -82 -293 -362 -125 -529 65 -66 125 -90 225 -90 100 0 160 24 225 90 66 65 90 125 90 225 0 100 -24 160 -90 225 -82 82 -222 116 -325 79z"/>
                            <path d="M540 2864 c-227 -82 -293 -362 -125 -529 65 -66 125 -90 225 -90 100 0 160 24 225 90 66 65 90 125 90 225 0 100 -24 160 -90 225 -82 82 -222 116 -325 79z"/>
                            <path d="M640 1760 l0 -160 367 0 368 0 -528 -528 -527 -527 112 -113 113 -112 527 527 528 528 0 -368 0 -367 160 0 160 0 0 640 0 640 -640 0 -640 0 0 -160z"/>
                            <path d="M3260 1264 c-227 -82 -293 -362 -125 -529 65 -66 125 -90 225 -90 100 0 160 24 225 90 66 65 90 125 90 225 0 100 -24 160 -90 225 -82 82 -222 116 -325 79z"/>
                        </g>
                    </svg>
                    <h1 style="{styles['heading']}">AutoNetCan</h1>
                    <p style="{styles['secondary_text']}; font-style: italic;">An Automated Web Server to Construct Biomolecular Networks for Translational Cancer Systems Biology</p>
                </a>
            </div>
            """
        except Exception as e:
            logger.error(f"Error in get_email_header: {str(e)}")
            raise

    @classmethod
    def get_email_footer(cls):
        """Returns the standard footer HTML for all emails"""
        try:
            styles = cls.get_base_styles()
            return f"""
            <div style="margin-top: 30px; padding-top: 20px; border-top: 2px solid #eaeaea;">
                <p style="{styles['secondary_text']}; margin-bottom: 5px;">Best regards,</p>
                <p style="{styles['secondary_text']}; margin-top: 0;">The AutoNetCan Team</p>
                <p style="{styles['secondary_text']}; margin-top: 20px;">
                    Biomedical Informatics and Engineering Research Laboratory (BIRL)<br>
                    Lahore University of Management Sciences (LUMS)<br>
                    Lahore, Pakistan
                </p>
            </div>
            """
        except Exception as e:
            logger.error(f"Error in get_email_footer: {str(e)}")
            raise

    @classmethod
    def get_environment_banner_html(cls) -> str:
        """Banner shown at the top of admin emails indicating dev/debug vs production."""
        env = get_deployment_environment()
        banner_styles = {
            "production": ("#d4edda", "#155724", "#28a745"),
            "debug": ("#fff3cd", "#856404", "#ffc107"),
            "development": ("#e2e3e5", "#383d41", "#6c757d"),
        }
        bg, text, border = banner_styles[env.kind]
        return f"""
            <div style="background-color: {bg}; color: {text}; border: 2px solid {border};
                border-radius: 6px; padding: 12px 16px; margin-bottom: 20px; text-align: center;">
                <strong>Environment:</strong> {env.label}
                <span style="font-size: 0.9em; display: block; margin-top: 4px;">
                    This admin notification was sent from the <strong>{env.subject_tag}</strong> deployment.
                </span>
            </div>
        """

    @classmethod
    def get_admin_email_subject(cls, subject: str) -> str:
        """Prefix admin email subjects with the deployment tag (e.g. [DEV], [PROD])."""
        env = get_deployment_environment()
        return f"[{env.subject_tag}] {subject}"

    @classmethod
    def get_email_wrapper(cls, content: str, *, for_admins: bool = False) -> str:
        """Wraps email content in a consistent HTML structure"""
        try:
            styles = cls.get_base_styles()
            environment_banner = cls.get_environment_banner_html() if for_admins else ""
            return f"""
            <html>
                <body style="{styles['body']}">
                    {cls.get_email_header()}
                    <div style="{styles['container']}">
                        {environment_banner}
                        {content}
                        {cls.get_email_footer()}
                    </div>
                </body>
            </html>
            """
        except Exception as e:
            logger.error(f"Error in get_email_wrapper: {str(e)}")
            raise

    @classmethod
    async def send_email_async(cls, to_email: str, subject: str, body: str, is_html: bool = False, max_retries: int = 3, retry_delay: int = 5):
        """
        Send an email using SMTP configuration with retry mechanism and response verification.
        
        Args:
            to_email (str): Recipient email address
            subject (str): Email subject
            body (str): Email body content
            is_html (bool): If True, sends email as HTML format
            max_retries (int): Maximum number of retry attempts
            retry_delay (int): Delay in seconds between retries
        
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        try:
            if not all([cls.smtp_host, cls.smtp_port, cls.smtp_username, cls.smtp_password, cls.from_email]):
                raise ValueError("Missing required SMTP configuration")

            # Create message
            message = MIMEMultipart()
            message['From'] = cls.from_email
            message['To'] = to_email
            message['Subject'] = subject

            # Add body
            content_type = 'html' if is_html else 'plain'
            message.attach(MIMEText(body, content_type))

            retry_count = 0
            last_error = None

            while retry_count < max_retries:
                try:
                    # Create SMTP session
                    with smtplib.SMTP(cls.smtp_host, cls.smtp_port) as server:
                        server.starttls()
                        
                        # Verify connection
                        if server.noop()[0] != 250:
                            raise smtplib.SMTPException("Failed to establish connection with SMTP server")
                        
                        # Login and verify
                        login_response = server.login(cls.smtp_username, cls.smtp_password)
                        if login_response[0] != 235:  # 235 is the success code for authentication
                            raise smtplib.SMTPException(f"Login failed with response: {login_response}")
                        
                        # Verify recipient
                        verify_response = server.verify(to_email)
                        if verify_response[0] not in [250, 251, 252]:  # These are success codes for recipient verification
                            raise smtplib.SMTPException(f"Recipient verification failed: {to_email}")
                        
                        # Send email with explicit verification
                        try:
                            server.send_message(message)
                            # Verify the message was accepted
                            if server.noop()[0] != 250:
                                raise smtplib.SMTPException("Failed to verify message delivery")
                        except smtplib.SMTPResponseException as e:
                            if e.smtp_code not in [250, 251, 252]:  # Success codes for message acceptance
                                raise
                        
                    logger.info(f"Email sent and verified successfully to {to_email} on attempt {retry_count + 1}")
                    return True

                except smtplib.SMTPResponseException as e:
                    last_error = e
                    retry_count += 1
                    error_msg = f"SMTP Response Error (Code: {e.smtp_code}): {e.smtp_error}"
                    
                    if retry_count < max_retries:
                        logger.warning(f"{error_msg} on attempt {retry_count} while sending email to {to_email}. Retrying in {retry_delay} seconds...")
                        await asyncio.sleep(retry_delay)
                    else:
                        logger.error(f"Failed to send email to {to_email} after {max_retries} attempts. Last error: {error_msg}")
                        return False

                except smtplib.SMTPException as e:
                    last_error = e
                    retry_count += 1
                    
                    if retry_count < max_retries:
                        logger.warning(f"SMTP error on attempt {retry_count} while sending email to {to_email}: {str(e)}. Retrying in {retry_delay} seconds...")
                        await asyncio.sleep(retry_delay)
                    else:
                        logger.error(f"Failed to send email to {to_email} after {max_retries} attempts. Last error: {str(e)}")
                        return False

                except Exception as e:
                    last_error = e
                    retry_count += 1
                    
                    if retry_count < max_retries:
                        logger.warning(f"Error on attempt {retry_count} while sending email to {to_email}: {str(e)}. Retrying in {retry_delay} seconds...")
                        await asyncio.sleep(retry_delay)
                    else:
                        logger.error(f"Failed to send email to {to_email} after {max_retries} attempts. Last error: {str(e)}")
                        return False

            return False

        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {str(e)}")
            return False

    @classmethod
    async def send_request_confirmation(cls, to_email: str, request_details: NetworkFormRequest, job_queue_position: tuple = None):
        """
        Send a confirmation email for auto net generation request submission.
        
        Args:
            to_email (str): User's email address
            request_details (NetworkFormRequest): Request details object
            job_queue_position (tuple): Optional tuple of (position, total) for queue status
        
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        try:
            styles = cls.get_base_styles()
            content = f"""
                <h2 style="{styles['heading']}">Request Confirmation</h2>
                <p style="{styles['text']}">Thank you for submitting your network generation request to AutoNetCan.</p>
                <p style="{styles['text']}">We have received your request and started processing it.</p>
                <p style="{styles['text']}">Upon completion, you will be notified via email.</p>
            """
            if job_queue_position is not None and job_queue_position[0] != 0:
                position, total = job_queue_position
                content += f"""
                    <div style="background-color: #f8f9fa; border-left: 4px solid #0d6efd; padding: 15px; margin: 10px 0; border-radius: 4px;">
                        <p style="{styles['text']}">
                            Queue Status: <strong>Position {position}</strong> of <strong>{total}</strong>
                            <br>
                            <span style="color: #6c757d; font-size: 0.9em;">Your request will be processed when it reaches the front of the queue.</span>
                        </p>
                    </div>
                """

            # Section 1 Cancer 
            content += f"""
                            <div style="margin-bottom: 20px;">
                                <h4 style="{styles['heading']}; font-size: 1.1em; margin: 10px 0; padding: 8px; background-color: #f1f5f9; border-radius: 4px;">Cancer Type</h4>
                                <table style="width: 100%; border-collapse: collapse; margin-bottom: 10px;">
                                    <tbody>
                                        <tr>
                                            <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Cancer Type</strong></td>
                                            <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{request_details.cancer_type.value}</td>
                                        </tr>
                                    </tbody>
                                </table>
                            </div>
                        """
            
            # Section 2 Gene Expression Parameters

            if request_details.gene_expression:
                content += f"""
                    <div style="margin-bottom: 20px;">
                        <h4 style="{styles['heading']}; font-size: 1.1em; margin: 10px 0; padding: 8px; background-color: #f1f5f9; border-radius: 4px;">Gene Expression Parameters</h4>
                    </div>
                    <table style="width: 100%; border-collapse: collapse; margin-bottom: 10px;">
                        <tbody>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>DEGs Project</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{request_details.degs_project}</td>
                            </tr>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Min Log₂ Fold Change</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{request_details.min_log2_fold_change}</td>
                            </tr>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Max Log₂ Fold Change</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{request_details.max_log2_fold_change}</td>
                            </tr>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>p-value</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{request_details.p_value}</td>
                            </tr>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Download DEGs Files</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{'Yes'if request_details.download_degs_files else 'No'}</td>
                            </tr>
                        </tbody>
                    </table>
                """
            

            # Section 3 Mutational Frequency
            if request_details.get_frequently_mutated_nodes:
                content += f"""
                    <div style="margin-bottom: 20px;">
                        <h4 style="{styles['heading']}; font-size: 1.1em; margin: 10px 0; padding: 8px; background-color: #f1f5f9; border-radius: 4px;">Mutational Frequency</h4>
                    </div>
                    <table style="width: 100%; border-collapse: collapse; margin-bottom: 10px;">
                        <tbody>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Download Mutational Frequency Files</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{'Yes'if request_details.download_frequently_mutated_nodes_files else 'No'}</td>
                            </tr>
                        </tbody>
                    </table>
                """
            
            #Section 4 FDA Approved Therapies
            if request_details.fda_approved_therapies:
                content += f"""
                    <div style="margin-bottom: 20px;">
                        <h4 style="{styles['heading']}; font-size: 1.1em; margin: 10px 0; padding: 8px; background-color: #f1f5f9; border-radius: 4px;">FDA Approved Therapies</h4>
                    </div>
                    <table style="width: 100%; border-collapse: collapse; margin-bottom: 10px;">
                        <tbody>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>FDA Approved Therapies</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">
                                    {', '.join([f"{therapy.fda_therapy.value}: ({', '.join(therapy.related_drugs)})" for therapy in request_details.fda_approved_therapies])}
                                </td>
                            </tr>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Download FDA Approved Therapies Files</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{'Yes'if request_details.download_fda_approved_therapies_files else 'No'}</td>
                            </tr>
                        </tbody>
                    </table>
                """
            
            #Section 5 In-Trial Therapies
            if request_details.clinical_trial_phases:
                content += f"""
                    <div style="margin-bottom: 20px;">
                        <h4 style="{styles['heading']}; font-size: 1.1em; margin: 10px 0; padding: 8px; background-color: #f1f5f9; border-radius: 4px;">Clinical Trials</h4>
                    </div>
                    <table style="width: 100%; border-collapse: collapse; margin-bottom: 10px;">
                        <tbody>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>In-Trial Therapies</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{', '.join([phase.value for phase in request_details.clinical_trial_phases])}</td>
                            </tr>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Download In-Trial Therapies Files</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{'Yes'if request_details.download_clinical_trial_files else 'No'}</td>
                            </tr>
                        </tbody>
                    </table>
                """

            #Section 6 Experimental Therapies
            if request_details.exp_therapies:
                content += f"""
                    <div style="margin-bottom: 20px;">
                        <h4 style="{styles['heading']}; font-size: 1.1em; margin: 10px 0; padding: 8px; background-color: #f1f5f9; border-radius: 4px;">Experimental Therapies</h4>
                    </div>
                    <table style="width: 100%; border-collapse: collapse; margin-bottom: 10px;">
                        <tbody>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Z-Score</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{request_details.exp_therapies_z_score}</td>
                            </tr>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Download Experimental Therapies Files</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{'Yes'if request_details.download_exp_therapies_files else 'No'}</td>
                            </tr>
                        </tbody>
                    </table>
                """

            #Section 7 Repair Pathways
            if request_details.repair_pathways:
                content += f"""
                    <div style="margin-bottom: 20px;">
                        <h4 style="{styles['heading']}; font-size: 1.1em; margin: 10px 0; padding: 8px; background-color: #f1f5f9; border-radius: 4px;">Repair Pathways</h4>
                    </div>  
                    <table style="width: 100%; border-collapse: collapse; margin-bottom: 10px;">
                        <tbody>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Repair Pathways</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{', '.join([pathway.value for pathway in request_details.repair_pathways])}</td>
                            </tr>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Download Repair Pathways Files</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{'Yes'if request_details.download_repair_pathways_files else 'No'}</td>
                            </tr>
                        </tbody>
                    </table>
                """

            #Section 8 Signature Genes
            if request_details.signature_genes:
                content += f"""
                    <div style="margin-bottom: 20px;">
                        <h4 style="{styles['heading']}; font-size: 1.1em; margin: 10px 0; padding: 8px; background-color: #f1f5f9; border-radius: 4px;">Signature Genes</h4>
                    </div>
                    <table style="width: 100%; border-collapse: collapse; margin-bottom: 10px;">
                        <tbody>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Signature Genes</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{', '.join([gene.value for gene in request_details.signature_genes])}</td>
                            </tr>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Download Signature Genes Files</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{'Yes'if request_details.download_signature_genes_files else 'No'}</td>
                            </tr>
                        </tbody>
                    </table>
                """
                if request_details.panels_enabled:
                    content += f"""
                        <div style="margin-bottom: 20px;">
                            <h4 style="{styles['heading']}; font-size: 1.1em; margin: 10px 0; padding: 8px; background-color: #f1f5f9; border-radius: 4px;">Panels</h4>
                            <table style="width: 100%; border-collapse: collapse; margin-bottom: 10px;">
                                <tbody>
                                    <tr>
                                        <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Panels</strong></td>
                                        <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{', '.join([panel for panel in request_details.panels])}</td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                """

            #Section 9 Node Enrichment
            if request_details.node_enrichment:
                content += f"""
                    <div style="margin-bottom: 20px;">
                        <h4 style="{styles['heading']}; font-size: 1.1em; margin: 10px 0; padding: 8px; background-color: #f1f5f9; border-radius: 4px;">Node Enrichment</h4>
                    </div>
                    <table style="width: 100%; border-collapse: collapse; margin-bottom: 10px;">
                        <tbody>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Node Enrichment Library</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{request_details.enrichment_libraries.value}</td>
                            </tr>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Node Enrichment Library Files</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{', '.join([file for file in request_details.enrichment_library_files])}</td>
                            </tr>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Node Sets to be Enriched</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{', '.join([node_set.value for node_set in request_details.node_sets_to_be_enriched])}</td>
                            </tr>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Min Gene Set Size</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{request_details.min_gene_set_size}</td>
                            </tr>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Max Gene Set Size</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{request_details.max_gene_set_size}</td>
                            </tr>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>p-adjust Threshold</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{request_details.padjust_threshold}</td>
                            </tr>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Download Enrichment Files</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{'Yes'if request_details.download_enrichment_files else 'No'}</td>
                            </tr>
                        </tbody>
                    </table>
                """


            #Section 10 Edge Connectivity
            if request_details.edge_connectivity:
                content += f"""
                    <div style="margin-bottom: 20px;">
                        <h4 style="{styles['heading']}; font-size: 1.1em; margin: 10px 0; padding: 8px; background-color: #f1f5f9; border-radius: 4px;">Edge Connectivity</h4>
                    </div>
                    <table style="width: 100%; border-collapse: collapse; margin-bottom: 10px;">
                        <tbody>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Edge Connectivity</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{ 'Yes' if request_details.edge_connectivity else 'No'}</td>
                            </tr>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Download Edge Connectivity Files</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{'Yes'if request_details.download_edge_connectivity_files else 'No'}</td>
                            </tr>
                        </tbody>
                    </table>
                """

            #Section 11 Boolean Modeling
            if request_details.boolean_modelling:
                content += f"""
                    <div style="margin-bottom: 20px;">
                        <h4 style="{styles['heading']}; font-size: 1.1em; margin: 10px 0; padding: 8px; background-color: #f1f5f9; border-radius: 4px;">Logical Rules Modeling</h4>
                    </div>
                    <table style="width: 100%; border-collapse: collapse; margin-bottom: 10px;">
                        <tbody>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>GDC-specific Project</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{request_details.boolean_modelling_project}</td>
                            </tr>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Logical Method</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{request_details.boolean_modelling_method.value}</td>
                            </tr>
                            <tr>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Download Logical Rules Modeling Files</strong></td>
                                <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{'Yes'if request_details.download_boolean_modelling_files else 'No'}</td>
                            </tr>
                        </tbody>
                    </table>
                """

            #Section 12 Contact Information
            content += f"""
                <div style="margin-bottom: 20px;">
                    <h4 style="{styles['heading']}; font-size: 1.1em; margin: 10px 0; padding: 8px; background-color: #f1f5f9; border-radius: 4px;">Contact Information</h4>
                </div>
                <table style="width: 100%; border-collapse: collapse; margin-bottom: 10px;">
                    <tbody>
                        <tr>
                            <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; background-color: #f8fafc; width: 40%;"><strong>Contact Information</strong></td>
                            <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{request_details.user_email}</td>
                        </tr>
                    </tbody>
                </table>
            """

            content += f"""
                <p style="{styles['text']}">If you have any questions, please don't hesitate to contact us at:</p>
                <ul style="list-style-type: none; padding-left: 0;">
                    <li style="{styles['text']}">Email: safee.ullah.chaudhary@gmail.com</li>
                    <li style="{styles['text']}">Phone: +92 (42) 3560 8352</li>
                </ul>
            """

            return await cls.send_email_async(
                to_email=to_email,
                subject="AutoNetCan - Network Generation Request Confirmation",
                body=cls.get_email_wrapper(content),
                is_html=True
            )
        except Exception as e:
            #print the full error traceback
            print(tb.format_exc())
            logger.error(f"Error in send_request_confirmation: {str(e)}")
            return False

    @classmethod
    async def send_network_generation_complete(cls, to_email: str, result_download_url: str, network_object_url: str):
        """
        Send an email notification when network generation is complete.

        Args:
            to_email (str): User's email address
            result_download_url (str): URL where the generated network results can be downloaded
        
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        try:
            if not result_download_url:
                raise ValueError("Result download URL is required")

            styles = cls.get_base_styles()
            content = f"""
                <h2 style="{styles['heading']}">Network Generation Complete</h2>
                <p style="{styles['text']}">Your network generation request has been successfully processed.</p>
                
                <div style="{styles['box']}">
                    <h3 style="{styles['heading']}">Download Your Results</h3>
                    <p style="{styles['text']}">Click the link below to download your network generation results:</p>
                    <p style="text-align: center;">
                        <a href="{result_download_url}" style="{styles['button']}">Download Results</a>
                    </p>
                    <p style="{styles['text']}">Click the link below to visualize your network on the AutoNetCan platform:</p>
                    <p style="text-align: center;">
                        <a href="{network_object_url}" style="{styles['button']}">Visualize Network</a>
                    </p>
                    <p style="font-size: 0.9em; {styles['secondary_text']}">Note: These links will expire in 24 hours.</p>
                </div>
                
                <p style="{styles['text']}">If you have any questions about your results or need assistance, please don't hesitate to contact us at:</p>
                <ul style="list-style-type: none; padding-left: 0;">
                    <li style="{styles['text']}">Email: safee.ullah.chaudhary@gmail.com</li>
                    <li style="{styles['text']}">Phone: +92 (42) 3560 8352</li>
                </ul>
            """

            return await cls.send_email_async(
                to_email=to_email,
                subject="AutoNetCan - Network Generation Complete",
                body=cls.get_email_wrapper(content),
                is_html=True
            )
        except Exception as e:
            logger.error(f"Error in send_network_generation_complete: {str(e)}")
            return False

    @classmethod
    def handle_contact_form(cls, user_email: str, name: str, subject: str, message: str):
        """
        Handle contact form submission by sending email to admin and confirmation to user.
        
        Args:
            user_email (str): Sender's email address
            name (str): Sender's name
            subject (str): Email subject
            message (str): Message content
        
        Returns:
            bool: True if both emails sent successfully, False otherwise
        """
        try:
            if not all([user_email, name, subject, message]):
                raise ValueError("All contact form fields are required")

            styles = cls.get_base_styles()
            
            # Admin email
            admin_content = f"""
                <h2 style="{styles['heading']}">New Contact Form Submission</h2>
                <div style="{styles['box']}">
                    <p style="{styles['text']}"><strong>From:</strong> {name} ({user_email})</p>
                    <p style="{styles['text']}"><strong>Subject:</strong> {subject}</p>
                    <p style="{styles['text']}"><strong>Message:</strong></p>
                    <p style="white-space: pre-wrap; {styles['text']}">{message}</p>
                </div>
            """

            # User confirmation email
            user_content = f"""
                <h2 style="{styles['heading']}">Thank You for Contacting Us</h2>
                <p style="{styles['text']}">Dear {name},</p>
                <p style="{styles['text']}">We have received your message and will get back to you as soon as possible.</p>
                
                <div style="{styles['box']}">
                    <h3 style="{styles['heading']}">Your Message Details:</h3>
                    <p style="{styles['text']}"><strong>Subject:</strong> {subject}</p>
                    <p style="{styles['text']}"><strong>Message:</strong></p>
                    <p style="white-space: pre-wrap; {styles['text']}">{message}</p>
                </div>
            """

            admin_emails = get_admin_emails()
            if not admin_emails:
                admin_emails = ["muhammad_sultan@lums.edu.pk"]
                

            # Send both emails
            for admin_email in admin_emails:
                admin_email_sent = cls.send_email_async(
                    to_email=admin_email,
                    subject=cls.get_admin_email_subject(f"Contact Form Submission: {subject}"),
                    body=cls.get_email_wrapper(admin_content, for_admins=True),
                    is_html=True
                )
            
            user_email_sent = cls.send_email_async(
                to_email=user_email,
                subject="AutoNetCan - We've Received Your Message",
                body=cls.get_email_wrapper(user_content),
                is_html=True
            )
            
            return admin_email_sent and user_email_sent
        except Exception as e:
            logger.error(f"Error in handle_contact_form: {str(e)}")
            return False

    @classmethod
    def send_test_email(cls, to_email: str) -> bool:
        """
        Send a test email to verify email configuration.
        
        Args:
            to_email (str): Email address to send the test email to
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        try:
            styles = cls.get_base_styles()
            content = f"""
                <h2 style="{styles['heading']}">Test Email</h2>
                <p style="{styles['text']}">This is a test email from AutoNetCan to verify that the email service is working correctly.</p>
                <div style="{styles['box']}">
                    <p style="{styles['text']}">If you received this email, it means:</p>
                    <ul style="{styles['text']}">
                        <li>SMTP configuration is correct</li>
                        <li>Email sending functionality is working</li>
                        <li>HTML formatting is rendering properly</li>
                    </ul>
                </div>
                <p style="{styles['text']}">You can now proceed with using the email service for actual notifications.</p>
            """
            
            wrapped_content = cls.get_email_wrapper(content)
            return cls.send_email_async(
                to_email=to_email,
                subject="AutoNetCan - Test Email",
                body=wrapped_content,
                is_html=True
            )
            
        except Exception as e:
            logger.error(f"Error sending test email: {str(e)}")
            return False

    @classmethod
    async def send_network_generation_error(cls, error_message: str, traceback: str, request_parameters: Dict[str, Any]):
        """
        Send an error notification email when network generation fails.
        
        Args:
            error_message (str): Main error message
            traceback (str): Full error traceback
            request_parameters (dict): Parameters that were used in the request
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        try:
            styles = cls.get_base_styles()
            
            # Get admin emails from environment
            admin_emails = get_admin_emails()
            
            # Helper function to extract enum values
            def extract_enum_value(obj):
                """Extract the actual value from enum objects, otherwise return string representation"""
                if hasattr(obj, 'value'):
                    return obj.value
                return str(obj)
            
            # Format the request parameters for better readability
            formatted_params = json.dumps(
                {k: extract_enum_value(v) for k, v in request_parameters.items() if k != 'traceback'}, 
                indent=2, ensure_ascii=False
            )
            
            # Create HTML content
            content = f"""
                <h2 style="{styles['heading']}">Network Generation Error</h2>
                <p style="{styles['text']}">An error occurred during network generation processing.</p>
                
                <div style="{styles['box']}">
                    <h3 style="{styles['heading']}">Error Details</h3>
                    <p style="color: #e53e3e; font-weight: bold;">{error_message}</p>
                </div>
                
                <div style="{styles['box']}">
                    <h3 style="{styles['heading']}">Traceback</h3>
                    <pre style="white-space: pre-wrap; font-family: monospace; font-size: 12px; background-color: #edf2f7; padding: 10px; overflow-x: auto;">{traceback}</pre>
                </div>
                
                <div style="{styles['box']}">
                    <h3 style="{styles['heading']}">Request Parameters</h3>
                    <pre style="white-space: pre-wrap; font-family: monospace; font-size: 12px; background-color: #edf2f7; padding: 10px; overflow-x: auto;">{formatted_params}</pre>
                </div>
            """
            
            html_body = cls.get_email_wrapper(content, for_admins=True)
            subject = cls.get_admin_email_subject("⚠️ AutoNetCan Network Generation Error")
            
            # Send emails asynchronously to all admins
            tasks = []
            for admin_email in admin_emails:
                task = cls.send_email_async(admin_email, subject, html_body, is_html=True)
                tasks.append(task)
            
            # Wait for all emails to be sent
            results = await asyncio.gather(*tasks)
            return all(results)
            
        except Exception as e:
            logger.error(f"Failed to send error notification email: {str(e)}")
            return False
    

    @classmethod
    def convert_request_to_json(cls, request_details):
        """
        Convert request details to a JSON-serializable format with proper enum value extraction.
        Returns JSON in the exact format expected by the API endpoint for testing.
        """
        def extract_enum_value(obj):
            """Extract the actual value from enum objects, otherwise return string representation"""
            if hasattr(obj, 'value'):
                return obj.value
            return str(obj)
        
        def process_value(value):
            """Recursively process values to extract enum values and handle JSON serialization"""
            if value is None:
                return None
            elif isinstance(value, (str, int, float, bool)):
                return value
            elif isinstance(value, list):
                return [process_value(item) for item in value]
            elif isinstance(value, dict):
                return {k: process_value(v) for k, v in value.items()}
            elif hasattr(value, 'model_dump'):  # Pydantic v2 model
                try:
                    item_dict = value.model_dump()
                    processed_item = {}
                    for item_key, item_value in item_dict.items():
                        processed_item[item_key] = process_value(item_value)
                    return processed_item
                except Exception as e:
                    # Fallback: try to convert to dict if model_dump fails
                    try:
                        item_dict = value.dict()
                        processed_item = {}
                        for item_key, item_value in item_dict.items():
                            processed_item[item_key] = process_value(item_value)
                        return processed_item
                    except Exception:
                        # If both methods fail, return string representation
                        return str(value)
            else:
                return extract_enum_value(value)
        
        # Convert the request details to a dictionary using Pydantic v2 method
        try:
            request_dict = request_details.model_dump()
        except Exception:
            # Fallback to dict() method if model_dump fails
            try:
                request_dict = request_details.dict()
            except Exception as e:
                logger.error(f"Failed to convert request details to dict: {str(e)}")
                # Return a basic representation if all methods fail
                return {"error": "Failed to serialize request details", "user_email": getattr(request_details, 'user_email', 'unknown')}
        
        # Process the dictionary to extract enum values and format for API testing
        processed_dict = {}
        for key, value in request_dict.items():
            try:
                processed_dict[key] = process_value(value)
            except Exception as e:
                logger.warning(f"Failed to process value for key '{key}': {str(e)}")
                processed_dict[key] = str(value)  # Fallback to string representation
        
        # Ensure proper data types for API compatibility
        # Convert string booleans to actual booleans
        for key, value in processed_dict.items():
            if isinstance(value, str):
                if value.lower() == 'true':
                    processed_dict[key] = True
                elif value.lower() == 'false':
                    processed_dict[key] = False
                elif value.lower() == 'null' or value == '':
                    processed_dict[key] = None
                # Try to convert numeric strings to numbers
                elif value.replace('.', '').replace('-', '').isdigit():
                    try:
                        if '.' in value:
                            processed_dict[key] = float(value)
                        else:
                            processed_dict[key] = int(value)
                    except ValueError:
                        pass  # Keep as string if conversion fails
        
        # Validate that the result is JSON serializable
        try:
            json.dumps(processed_dict, ensure_ascii=False)
        except (TypeError, ValueError) as e:
            logger.error(f"JSON serialization failed: {str(e)}")
            # Return a simplified version if JSON serialization fails
            return {
                "user_email": processed_dict.get("user_email", "unknown"),
                "cancer_type": str(processed_dict.get("cancer_type", "unknown")),
                "error": "Some parameters could not be serialized to JSON"
            }
        
        return processed_dict

    @classmethod
    def format_json_for_email(cls, data, indent=2):
        """
        Safely format JSON data for email display with proper error handling.
        
        Args:
            data: The data to format as JSON
            indent: JSON indentation level
            
        Returns:
            str: Formatted JSON string or error message
        """
        try:
            return json.dumps(data, indent=indent, ensure_ascii=False, default=str)
        except (TypeError, ValueError) as e:
            logger.error(f"JSON formatting failed: {str(e)}")
            return f"Error formatting JSON: {str(e)}\nData type: {type(data)}"

    @classmethod
    async def send_admin_network_request_notification_async(cls, request_details: NetworkFormRequest, job_id: str, job_queue_position: int = 0):
        """
        Async version of send_admin_network_request_notification.
        """
        try:
            styles = cls.get_base_styles()
            
            # Get admin emails
            admin_emails = get_admin_emails()
            if not admin_emails:
                admin_emails = ["muhammad_sultan@lums.edu.pk"]
            
            # Convert request details to JSON format
            request_json = cls.convert_request_to_json(request_details)
            formatted_json = cls.format_json_for_email(request_json)
            
            content = f"""
                <h2 style="{styles['heading']}">🔔 New Analysis Started</h2>
                <p style="{styles['text']}">
                    A user (<strong>{request_details.user_email}</strong>) has initiated a new network construction analysis on AutoNetCan.
                </p>
                <p style="{styles['text']}">Job ID: {job_id}</p>
                """    
            if job_queue_position is not None and job_queue_position > 0:
                content += f"""
                    <div style="background-color: #f8f9fa; border-left: 4px solid #0d6efd; padding: 15px; margin: 10px 0; border-radius: 4px;">
                        <p style="{styles['text']}">
                            Queue Status: <strong>Position {job_queue_position}</strong>
                            <br>
                            <span style="color: #6c757d; font-size: 0.9em;">Your request will be processed when it reaches the front of the queue.</span>
                        </p>
                    </div>
                """
            content += f"""<div style="{styles['box']}">
                    <h3 style="{styles['heading']}">Analysis Parameters (API Test Format)</h3>
                    <p style="{styles['text']}; margin-bottom: 10px;">
                        <strong>For API Testing:</strong> Copy the JSON below to test the <code>/Create-Network/network-create</code> endpoint. 
                        <span style="color: #28a745; font-weight: bold;">✅ This JSON is properly formatted and ready for direct use with curl or any API client.</span>
                    </p>
                    
                    <div style="margin-bottom: 15px;">
                        <button onclick="copyToClipboard('api-json')" style="background-color: #28a745; color: white; border: none; padding: 8px 16px; border-radius: 4px; cursor: pointer; font-size: 14px; margin-right: 10px;">
                            📋 Copy JSON
                        </button>
                        <span style="color: #6c757d; font-size: 12px;">Click to copy the JSON for API testing</span>
                    </div>
                    
                    <pre id="api-json" style="white-space: pre-wrap; font-family: monospace; font-size: 12px; background-color: #f8f9fa; padding: 10px; overflow-x: auto; border-radius: 4px; border-left: 4px solid #28a745; user-select: all; cursor: text;">{formatted_json}</pre>
                    
                    <div style="background-color: #fff3cd; border: 1px solid #ffeaa7; border-radius: 4px; padding: 10px; margin-top: 15px;">
                        <p style="margin: 0; color: #856404; font-size: 12px;">
                            <strong>💡 Tip:</strong> If the copy button doesn't work, simply select the JSON text above and press Ctrl+C (or Cmd+C on Mac) to copy it manually.
                        </p>
                    </div>
                </div>
                
                <script>
                function copyToClipboard(elementId) {{
                    const element = document.getElementById(elementId);
                    const text = element.textContent;
                    
                    if (navigator.clipboard && window.isSecureContext) {{
                        // Use modern clipboard API
                        navigator.clipboard.writeText(text).then(() => {{
                            showCopySuccess(elementId);
                        }}).catch(err => {{
                            fallbackCopyTextToClipboard(text, elementId);
                        }});
                    }} else {{
                        // Fallback for older browsers
                        fallbackCopyTextToClipboard(text, elementId);
                    }}
                }}
                
                function fallbackCopyTextToClipboard(text, elementId) {{
                    const textArea = document.createElement("textarea");
                    textArea.value = text;
                    textArea.style.top = "0";
                    textArea.style.left = "0";
                    textArea.style.position = "fixed";
                    document.body.appendChild(textArea);
                    textArea.focus();
                    textArea.select();
                    
                    try {{
                        const successful = document.execCommand('copy');
                        if (successful) {{
                            showCopySuccess(elementId);
                        }} else {{
                            showCopyError(elementId);
                        }}
                    }} catch (err) {{
                        showCopyError(elementId);
                    }}
                    
                    document.body.removeChild(textArea);
                }}
                
                function showCopySuccess(elementId) {{
                    const button = document.querySelector(`button[onclick="copyToClipboard('${{elementId}}')"]`);
                    const originalText = button.innerHTML;
                    button.innerHTML = '✅ Copied!';
                    button.style.backgroundColor = '#28a745';
                    
                    setTimeout(() => {{
                        button.innerHTML = originalText;
                        button.style.backgroundColor = '#28a745';
                    }}, 2000);
                }}
                
                function showCopyError(elementId) {{
                    const button = document.querySelector(`button[onclick="copyToClipboard('${{elementId}}')"]`);
                    const originalText = button.innerHTML;
                    button.innerHTML = '❌ Failed';
                    button.style.backgroundColor = '#dc3545';
                    
                    setTimeout(() => {{
                        button.innerHTML = originalText;
                        button.style.backgroundColor = '#28a745';
                    }}, 2000);
                }}
                </script>
                    
                  
                
                <p style="{styles['text']}; margin-top: 20px;">
                    <strong>Analysis Started:</strong> {request_details.user_email}<br>
                    <strong>Time:</strong> {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} UTC
                </p>
            """
            
            # Send emails asynchronously to all admins
            tasks = []
            for admin_email in admin_emails:
                task = cls.send_email_async(
                    to_email=admin_email,
                    subject=cls.get_admin_email_subject("🔔 New Analysis Started - AutoNetCan"),
                    body=cls.get_email_wrapper(content, for_admins=True),
                    is_html=True
                )
                tasks.append(task)
            
            # Wait for all emails to be sent
            results = await asyncio.gather(*tasks)
            return all(results)
            
        except Exception as e:
            logger.error(f"Failed to send admin network request notification: {str(e)}")
            return False
    

    @classmethod
    async def send_admin_network_completion_notification_async(
        cls,
        request_details_dict: Dict,
        result_download_url: str | None = None,
        network_object_url: str | None = None,
    ):
        """
        Send notification to administrators when network generation is complete.
        
        Args:
            request_details_dict: The complete request details
            result_download_url: URL where results can be downloaded
            network_object_url: URL to visualize the network on the platform
            
        Returns:
            bool: True if emails sent successfully, False otherwise
        """
        try:
            #convert request_details_dict to request_details object
            request_details = NetworkFormRequest(**request_details_dict)

            styles = cls.get_base_styles()
            
            # Get admin emails
            admin_emails = get_admin_emails()
            if not admin_emails:
                admin_emails = ["muhammad_sultan@lums.edu.pk"]
            
            # Convert request details to JSON format
            request_json = cls.convert_request_to_json(request_details)
            formatted_json = cls.format_json_for_email(request_json)
            
            results_links_section = ""
            if result_download_url:
                visualize_link_html = ""
                if network_object_url:
                    visualize_link_html = f"""
                    <p style="{styles['text']}">Visualize the network on the AutoNetCan platform:</p>
                    <p style="text-align: center;">
                        <a href="{network_object_url}" style="{styles['button']}">Visualize Network</a>
                    </p>
                    """
                results_links_section = f"""
                <div style="{styles['box']}">
                    <h3 style="{styles['heading']}">Results</h3>
                    <p style="{styles['text']}">Download the network generation results:</p>
                    <p style="text-align: center;">
                        <a href="{result_download_url}" style="{styles['button']}">Download Results</a>
                    </p>
                    {visualize_link_html}
                    <p style="font-size: 0.9em; {styles['secondary_text']}">Note: These links will expire in 24 hours.</p>
                </div>
                """

            content = f"""
                <h2 style="{styles['heading']}">🎉 Network Generation Complete</h2>
                <p style="{styles['text']}">
                    Network construction analysis has been completed for user <strong>{request_details.user_email}</strong>.
                </p>

                {results_links_section}

                <div style="{styles['box']}">
                    <h3 style="{styles['heading']}">Analysis Parameters (API Test Format)</h3>
                    <p style="{styles['text']}; margin-bottom: 10px;">
                        <strong>For API Testing:</strong> Copy the JSON below to test the <code>/Create-Network/network-create</code> endpoint. 
                        <span style="color: #28a745; font-weight: bold;">✅ This JSON is properly formatted and ready for direct use with curl or any API client.</span>
                    </p>
                    
                    <div style="margin-bottom: 15px;">
                        <button onclick="copyToClipboard('api-json')" style="background-color: #28a745; color: white; border: none; padding: 8px 16px; border-radius: 4px; cursor: pointer; font-size: 14px; margin-right: 10px;">
                            📋 Copy JSON
                        </button>
                        <span style="color: #6c757d; font-size: 12px;">Click to copy the JSON for API testing</span>
                    </div>
                    
                    <pre id="api-json" style="white-space: pre-wrap; font-family: monospace; font-size: 12px; background-color: #f8f9fa; padding: 10px; overflow-x: auto; border-radius: 4px; border-left: 4px solid #28a745; user-select: all; cursor: text;">{formatted_json}</pre>
                    
                    <div style="background-color: #fff3cd; border: 1px solid #ffeaa7; border-radius: 4px; padding: 10px; margin-top: 15px;">
                        <p style="margin: 0; color: #856404; font-size: 12px;">
                            <strong>💡 Tip:</strong> If the copy button doesn't work, simply select the JSON text above and press Ctrl+C (or Cmd+C on Mac) to copy it manually.
                        </p>
                    </div>
                </div>
                
                <script>
                function copyToClipboard(elementId) {{
                    const element = document.getElementById(elementId);
                    const text = element.textContent;
                    
                    if (navigator.clipboard && window.isSecureContext) {{
                        // Use modern clipboard API
                        navigator.clipboard.writeText(text).then(() => {{
                            showCopySuccess(elementId);
                        }}).catch(err => {{
                            fallbackCopyTextToClipboard(text, elementId);
                        }});
                    }} else {{
                        // Fallback for older browsers
                        fallbackCopyTextToClipboard(text, elementId);
                    }}
                }}
                
                function fallbackCopyTextToClipboard(text, elementId) {{
                    const textArea = document.createElement("textarea");
                    textArea.value = text;
                    textArea.style.top = "0";
                    textArea.style.left = "0";
                    textArea.style.position = "fixed";
                    document.body.appendChild(textArea);
                    textArea.focus();
                    textArea.select();
                    
                    try {{
                        const successful = document.execCommand('copy');
                        if (successful) {{
                            showCopySuccess(elementId);
                        }} else {{
                            showCopyError(elementId);
                        }}
                    }} catch (err) {{
                        showCopyError(elementId);
                    }}
                    
                    document.body.removeChild(textArea);
                }}
                
                function showCopySuccess(elementId) {{
                    const button = document.querySelector(`button[onclick="copyToClipboard('${{elementId}}')"]`);
                    const originalText = button.innerHTML;
                    button.innerHTML = '✅ Copied!';
                    button.style.backgroundColor = '#28a745';
                    
                    setTimeout(() => {{
                        button.innerHTML = originalText;
                        button.style.backgroundColor = '#28a745';
                    }}, 2000);
                }}
                
                function showCopyError(elementId) {{
                    const button = document.querySelector(`button[onclick="copyToClipboard('${{elementId}}')"]`);
                    const originalText = button.innerHTML;
                    button.innerHTML = '❌ Failed';
                    button.style.backgroundColor = '#dc3545';
                    
                    setTimeout(() => {{
                        button.innerHTML = originalText;
                        button.style.backgroundColor = '#28a745';
                    }}, 2000);
                }}
                </script>
                    
                    {f'''
                    <h4 style="{styles['heading']}; font-size: 1.1em;">Node Enrichment</h4>
                    <p style="{styles['text']}">
                        Library: {request_details.enrichment_libraries.value}<br>
                        Library Files: {', '.join([file for file in request_details.enrichment_library_files])}<br>
                        Node Sets: {', '.join([node_set.value for node_set in request_details.node_sets_to_be_enriched])}<br>
                        Min Gene Set Size: {request_details.min_gene_set_size}<br>
                        Max Gene Set Size: {request_details.max_gene_set_size}<br>
                        p-adjust Threshold: {request_details.padjust_threshold}<br>
                        Download Enrichment Files: {'Yes' if request_details.download_enrichment_files else 'No'}
                    </p>
                    ''' if request_details.node_enrichment else ''}
                    
                    {f'''
                    <h4 style="{styles['heading']}; font-size: 1.1em;">Edge Connectivity</h4>
                    <p style="{styles['text']}">
                        Edge Connectivity: {'Yes' if request_details.edge_connectivity else 'No'}<br>
                        Download Edge Connectivity Files: {'Yes' if request_details.download_edge_connectivity_files else 'No'}
                    </p>
                    ''' if request_details.edge_connectivity else ''}
                    
                    {f'''
                    <h4 style="{styles['heading']}; font-size: 1.1em;">Boolean Modeling</h4>
                    <p style="{styles['text']}">
                        Project: {request_details.boolean_modelling_project}<br>
                        Method: {request_details.boolean_modelling_method.value}<br>
                        Download Logical Rules Modeling Files: {'Yes' if request_details.download_boolean_modelling_files else 'No'}
                    </p>
                    ''' if request_details.boolean_modelling else ''}
                </div>
                
                <p style="{styles['text']}; margin-top: 20px;">
                    <strong>User Email:</strong> {request_details.user_email}<br>
                    <strong>Completion Time:</strong> {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} UTC
                </p>
            """
            
            # Send emails asynchronously to all admins
            tasks = []
            for admin_email in admin_emails:
                task = cls.send_email_async(
                    to_email=admin_email,
                    subject=cls.get_admin_email_subject("🎉 Network Generation Complete - AutoNetCan"),
                    body=cls.get_email_wrapper(content, for_admins=True),
                    is_html=True
                )
                tasks.append(task)
            
            # Wait for all emails to be sent
            results = await asyncio.gather(*tasks)
            return all(results)
            
        except Exception as e:
            logger.error(f"Failed to send admin network completion notification: {str(e)}")
            return False
    

    