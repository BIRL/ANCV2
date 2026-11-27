# Form Validation Best Practices

This document outlines the proper way to implement form validation in this Nuxt.js application using schema-based validation instead of manual validation logic.

## The Problem with Manual Validation

The original FDA Approved Therapies step had several issues:

1. **Manual validation logic** mixed with UI components
2. **Complex state management** for tracking validation states
3. **Inconsistent error handling** across different form fields
4. **Tight coupling** between UI logic and validation logic
5. **Hard to maintain** and error-prone code

## The Solution: Schema-Based Validation

### 1. Define Validation Schema

Always define your validation rules in the schema file (`schemas/createNetworkForm.ts`):

```typescript
// ✅ Good: Schema-based validation
fdaApprovedTherapies: yup.array().of(
  yup.object({
    therapy: yup.string().required(),
    relatedDrugs: yup.array().of(yup.string()).min(1, 'At least one drug must be selected for this therapy')
  })
).test('at-least-one-therapy-with-drugs', 'At least one therapy must have drugs selected', function(value) {
  if (!value || value.length === 0) return true; // Allow empty array (skip case)
  return value.some(therapy => therapy.relatedDrugs && therapy.relatedDrugs.length > 0);
}).default([]),
```

### 2. Use FormField with Error Handling

In your Vue components, use the `FormField` component with proper error handling:

```vue
<!-- ✅ Good: Proper error handling -->
<FormField
  name="fdaApprovedTherapies"
  v-slot="{ value, handleChange, errorMessage }"
>
  <!-- Your form content -->
  
  <!-- Schema-based error display -->
  <div v-if="getTherapyError(therapyData.therapy_category, errorMessage)" class="text-sm font-medium text-destructive">
    {{ getTherapyError(therapyData.therapy_category, errorMessage) }}
  </div>
  
  <!-- Global field error message -->
  <div v-if="errorMessage" class="mt-2">
    <FormMessage />
  </div>
</FormField>
```

### 3. Simple Validation Logic

Keep validation logic simple and focused on displaying errors:

```typescript
// ✅ Good: Simple error display logic
const getTherapyError = (
  therapyName: string,
  fieldError: string | undefined
) => {
  if (!fieldError) return null;

  const currentValue = props.form.values.fdaApprovedTherapies || [];
  const therapy = currentValue.find((t: any) => t.therapy === therapyName);

  if (!therapy) return null;

  // If this therapy has no drugs selected, show the error
  if (!therapy.relatedDrugs || therapy.relatedDrugs.length === 0) {
    return fieldError;
  }

  return null;
};
```

### 4. Validation on Form Submission

Use the form's built-in validation:

```typescript
// ✅ Good: Use form validation
const handleNext = async () => {
  const result = await props.form.validateField("fdaApprovedTherapies");
  if (result.valid) {
    emit("next");
  }
};
```

## Best Practices

### 1. Schema-First Approach

- **Always define validation rules in the schema**
- **Never implement validation logic in components**
- **Use descriptive error messages in the schema**

### 2. Component Structure

```vue
<template>
  <FormField name="fieldName" v-slot="{ value, handleChange, errorMessage }">
    <!-- Form content -->

    <!-- Error display -->
    <div v-if="errorMessage" class="mt-2">
      <FormMessage />
    </div>
  </FormField>
</template>

<script setup>
// Keep component logic focused on UI interactions
// Let the schema handle validation
</script>
```

### 3. Error Handling

- **Use `FormMessage` for global field errors**
- **Use custom error display for specific sub-field errors**
- **Always check for error existence before displaying**

### 4. State Management

- **Avoid manual validation state tracking**
- **Let the form handle validation state**
- **Use reactive form values for UI state**

## Examples

### Simple Field (CancerTypeStep.vue)

```vue
<FormField name="cancerType" v-slot="{ componentField }">
  <FormItem>
    <FormLabel>Type of Cancer</FormLabel>
    <FormControl>
      <Select v-bind="componentField">
        <!-- Select content -->
      </Select>
    </FormControl>
    <FormMessage />
  </FormItem>
</FormField>
```

### Complex Field (FdaApprovedTherapiesStep.vue)

```vue
<FormField
  name="fdaApprovedTherapies"
  v-slot="{ value, handleChange, errorMessage }"
>
  <!-- Complex form content -->
  
  <!-- Schema-based error display -->
  <div v-if="getTherapyError(therapyData.therapy_category, errorMessage)" class="text-sm font-medium text-destructive">
    {{ getTherapyError(therapyData.therapy_category, errorMessage) }}
  </div>
  
  <!-- Global field error message -->
  <div v-if="errorMessage" class="mt-2">
    <FormMessage />
  </div>
</FormField>
```

## Common Mistakes to Avoid

### ❌ Bad: Manual Validation Logic

```typescript
// Don't do this
const validatedTherapies = ref<Set<string>>(new Set());

const handleNext = async () => {
  // Mark all selected therapies as validated
  const currentValue = props.form.values.fdaApprovedTherapies || [];
  currentValue.forEach((therapy: any) => {
    validatedTherapies.value.add(therapy.therapy);
  });

  // Manual validation logic
  if (currentValue.length === 0) {
    // Show error
  }
};
```

### ❌ Bad: Validation in Component

```typescript
// Don't do this
const getTherapyError = (therapyName: string) => {
  // Manual validation logic here
  if (!therapy.relatedDrugs || therapy.relatedDrugs.length === 0) {
    return `At least one drug must be selected for ${therapyName}`;
  }
  return null;
};
```

### ✅ Good: Schema-Based Validation

```typescript
// Do this instead
const getTherapyError = (
  therapyName: string,
  fieldError: string | undefined
) => {
  if (!fieldError) return null;

  // Just check if this specific therapy should show the error
  const therapy = currentValue.find((t: any) => t.therapy === therapyName);
  if (!therapy || !therapy.relatedDrugs || therapy.relatedDrugs.length === 0) {
    return fieldError;
  }

  return null;
};
```

## Benefits of Schema-Based Validation

1. **Separation of Concerns**: Validation logic is separate from UI logic
2. **Reusability**: Schemas can be reused across different components
3. **Maintainability**: Changes to validation rules only require schema updates
4. **Consistency**: All form fields follow the same validation pattern
5. **Type Safety**: TypeScript integration provides better type checking
6. **Testing**: Schemas can be tested independently of UI components

## Migration Guide

To migrate from manual validation to schema-based validation:

1. **Move validation rules to schema**
2. **Remove manual validation state tracking**
3. **Use `FormField` with proper error handling**
4. **Simplify component logic to focus on UI interactions**
5. **Test validation behavior through the schema**

This approach results in cleaner, more maintainable code that properly separates concerns and leverages the power of the validation library.
