import type { ReactNode } from 'react'
import { Pressable, StyleSheet, Text, TextInput, View, type TextInputProps } from 'react-native'
import { color } from '../theme'

type ButtonProps = {
  label: string
  onPress: () => void
  kind?: 'plain' | 'primary' | 'danger'
  disabled?: boolean
  testID?: string
}

export function Button({ label, onPress, kind = 'plain', disabled, testID }: ButtonProps) {
  return (
    <Pressable
      testID={testID}
      accessibilityRole="button"
      accessibilityLabel={label}
      disabled={disabled}
      onPress={onPress}
      style={({ pressed }) => [styles.button, kind === 'primary' && styles.primary, (pressed || disabled) && styles.pressed]}
    >
      <Text style={[styles.buttonText, kind === 'primary' && styles.primaryText, kind === 'danger' && styles.dangerText]}>{label}</Text>
    </Pressable>
  )
}

type FieldProps = TextInputProps & { label: string; hint?: string }

export function Field({ label, hint, style, ...input }: FieldProps) {
  return (
    <View style={styles.field}>
      <Text style={styles.label}>{label}</Text>
      <TextInput
        accessibilityLabel={label}
        placeholderTextColor="#9AA0AA"
        style={[styles.input, input.multiline && styles.multiline, style]}
        {...input}
      />
      {hint && <Text style={styles.hint}>{hint}</Text>}
    </View>
  )
}

export function ErrorBox({ messages }: { messages: string[] }) {
  if (messages.length === 0) return null
  return (
    <View style={styles.error} accessibilityRole="alert">
      {messages.map((m) => (
        <Text key={m} style={styles.errorText}>{m}</Text>
      ))}
    </View>
  )
}

export function Notice({ children }: { children: ReactNode }) {
  return <Text style={styles.notice}>{children}</Text>
}

const styles = StyleSheet.create({
  button: {
    minHeight: 44,
    paddingHorizontal: 16,
    borderWidth: 1.5,
    borderColor: color.line,
    borderRadius: 6,
    backgroundColor: color.bg,
    alignItems: 'center',
    justifyContent: 'center',
  },
  primary: { borderColor: color.accent, backgroundColor: color.accent },
  pressed: { opacity: 0.6 },
  buttonText: { color: color.ink, fontSize: 15, fontWeight: '600' },
  primaryText: { color: '#FFFFFF' },
  dangerText: { color: color.danger },
  field: { marginBottom: 16 },
  label: { marginBottom: 4, color: color.dim, fontSize: 14, fontWeight: '600' },
  input: {
    minHeight: 44,
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderWidth: 1.5,
    borderColor: color.line,
    borderRadius: 6,
    backgroundColor: color.bg,
    color: color.ink,
    fontSize: 16,
  },
  multiline: { minHeight: 140, textAlignVertical: 'top' },
  hint: { marginTop: 4, color: color.dim, fontSize: 13, lineHeight: 19 },
  error: { marginBottom: 16, padding: 12, borderWidth: 1.5, borderColor: color.danger, borderRadius: 6, gap: 4 },
  errorText: { color: color.danger, fontSize: 14, fontWeight: '600', lineHeight: 21 },
  notice: { paddingVertical: 48, color: color.dim, fontSize: 16, textAlign: 'center' },
})
