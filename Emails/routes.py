from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import EmailStr
from .schemas.contact import ContactForm
from .services.email_service import EmailService

router = APIRouter(
    prefix="/emails",
    tags=["Emails"]
)

@router.post("/test")
async def send_test_email(email: EmailStr):
    """
    Send a test email to verify email service configuration.
    
    Args:
        email (EmailStr): The email address to send the test to
        
    Returns:
        JSONResponse: Success or error message
    """
    try:
        success = await EmailService.send_test_email(email)
        
        if success:
            return JSONResponse(
                content={
                    "status": "success",
                    "message": "Test email sent successfully. Please check your inbox."
                },
                status_code=200
            )
        else:
            raise HTTPException(
                status_code=500,
                detail="Failed to send test email. Please check the email service configuration."
            )
            
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred while sending test email: {str(e)}"
        )

@router.post("/contact")
async def handle_contact_form(contact_form: ContactForm):
    """
    Handle contact form submissions from the landing page.
    
    Args:
        contact_form (ContactForm): The contact form data containing name, email, subject, and message
    
    Returns:
        JSONResponse: Success or error message
    """
    try:
        # Send emails using the EmailService
        success = EmailService.handle_contact_form(
            user_email=contact_form.email,
            name=contact_form.name,
            subject=contact_form.subject,
            message=contact_form.message
        )
        
        if success:
            return JSONResponse(
                content={
                    "status": "success",
                    "message": "Your message has been sent successfully. We'll get back to you soon!"
                },
                status_code=200
            )
        else:
            raise HTTPException(
                status_code=500,
                detail="Failed to send message. Please try again later."
            )
            
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred while processing your request: {str(e)}"
        )

@router.post("/send_result_email")
async def send_result_email(email: EmailStr, result_zip_file: str):
    """
    Send a result email to the user with the result zip file.
    """
    try:
        success = await EmailService.send_network_generation_complete(email, result_zip_file)
        if success:
            return JSONResponse(
                content={
                    "status": "success",
                    "message": "Result email sent successfully. Please check your inbox."
                },
                status_code=200
            )
        else:
            raise HTTPException(
                status_code=500,
                detail="Failed to send result email. Please check the email service configuration."
            )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred while sending result email: {str(e)}"
        )
