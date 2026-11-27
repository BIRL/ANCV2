import type { Updater } from "@tanstack/vue-table";
import type { Ref } from "vue";
import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function valueUpdater<T extends Updater<any>>(
  updaterOrValue: T,
  ref: Ref
) {
  ref.value =
    typeof updaterOrValue === "function"
      ? updaterOrValue(ref.value)
      : updaterOrValue;
}

export async function safeParseResponse(response: Response): Promise<any> {
  const text = await response.text();

  try {
    // First try parsing as pure JSON
    return JSON.parse(text);
  } catch (e) {
    // If pure JSON parsing fails, try to extract JSON from multipart form-data
    const jsonMatch = text.match(/\{[\s\S]*\}/);
    if (jsonMatch) {
      try {
        return JSON.parse(jsonMatch[0]);
      } catch (innerError) {
        if (innerError instanceof Error) {
          throw new Error(
            "Failed to parse response data: " + innerError.message
          );
        }
        throw new Error("Failed to parse response data");
      }
    }
    throw new Error("No valid JSON found in response");
  }
}
