import { useForm } from "vee-validate";



// Utility function to validate multiple fields
export const validateMultipleFields = async (form: ReturnType<typeof useForm>, fieldsToValidate: string[]): Promise<boolean> => {
    for (const field of fieldsToValidate) {
        const result = await form.validateField(field);
        if (!result.valid) return false;
    }
    return true;
};
