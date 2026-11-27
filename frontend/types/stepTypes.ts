export interface FormStep {
    number: number;
    title: string;
    description: string;
    detailDescription: string;
    whatThisStepDoes: string[];
    tips: string[];
    validated: boolean;
    skipped: boolean;
    visited: boolean;
    colors: StepColors;
}

export interface StepColors {
    bg: string;
    border: string;
    hoverBg: string;
    hoverBorder: string;
    indicatorBg: string;
    indicatorBorder: string;
    selectedBg: string;
    selectedBorder: string;
}



export interface StepValidationResult {
    valid: boolean;
    errors?: string[];
}

export interface StepHandlers {
    handleNext: () => Promise<void>;
    handleSkip: () => void;
}

export interface StepConfig {
    fieldName: string;
    skipValues: Record<string, any>;
}



export type StepNumber = 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13;

export interface StepState {
    currentStep: StepNumber;
    validatedSteps: StepNumber[];
    skippedSteps: StepNumber[];
}