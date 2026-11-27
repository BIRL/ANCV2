import { useForm } from "vee-validate";

export interface StepHandlers {
    handleNext: () => Promise<void>;
    handleSkip: () => void;
}

export function useStepHandlers(
    form: ReturnType<typeof useForm>,
    emit: (event: string, ...args: any[]) => void,
    fieldName: string,
    skipValues: Record<string, any> = {}
): StepHandlers {
    const handleNext = async () => {
        const result = await form.validateField(fieldName);
        if (result.valid) {
            emit("next");
        }
    };

    const handleSkip = () => {
        // Reset the main field
        form.setFieldValue(fieldName, skipValues[fieldName] ?? false);

        // Reset any additional fields specified in skipValues
        Object.entries(skipValues).forEach(([field, value]) => {
            if (field !== fieldName) {
                form.setFieldValue(field, value);
            }
        });

        emit("skip");
    };

    return {
        handleNext,
        handleSkip,
    };
}

// Specialized handlers for complex steps
export function useComplexStepHandlers(
    form: ReturnType<typeof useForm>,
    emit: (event: string, ...args: any[]) => void,
    validationFields: string[],
    skipValues: Record<string, any> = {}
): StepHandlers {
    const handleNext = async () => {
        const validationPromises = validationFields.map(field =>
            form.validateField(field)
        );

        const results = await Promise.all(validationPromises);

        if (results.every((r) => r.valid)) {
            emit("next");
        }
    };

    const handleSkip = () => {
        Object.entries(skipValues).forEach(([field, value]) => {
            form.setFieldValue(field, value);
        });

        emit("skip");
    };

    return {
        handleNext,
        handleSkip,
    };
}