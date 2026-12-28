type ClassNameValue = string | undefined | null | false;

export function buildClassName(...classNames: ClassNameValue[]): string {
  return classNames.filter(Boolean).join(" ");
}
