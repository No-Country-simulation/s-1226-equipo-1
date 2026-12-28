export function omitKeys<Object extends object, Key extends keyof Object>(
  object: Object,
  keys: readonly Key[],
): Omit<Object, Key> {
  const result = { ...object };

  for (const key of keys) {
    delete result[key];
  }

  return result;
}
