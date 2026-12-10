import { ReactNode } from 'react';
import { StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { COLORS } from '@/constants/ui';

type Props = {
  title?: string;
  subtitle?: string;
  right?: ReactNode;
  onBack?: () => void;
};

export function AppHeader({ title = 'RECALL', subtitle, right, onBack }: Props) {
  return (
    <View style={styles.row}>
      <View style={styles.left}>
        {onBack ? (
          <TouchableOpacity onPress={onBack} style={styles.backButton} activeOpacity={0.75}>
            <Ionicons name="chevron-back" size={21} color={COLORS.text} />
          </TouchableOpacity>
        ) : (
          <View style={styles.dot} />
        )}
        <View>
          <Text style={styles.title}>{title}</Text>
          {!!subtitle && <Text style={styles.subtitle}>{subtitle}</Text>}
        </View>
      </View>
      {right}
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  left: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  dot: { width: 9, height: 9, borderRadius: 5, backgroundColor: COLORS.forest },
  title: { color: COLORS.forestDark, fontSize: 17, fontWeight: '800', letterSpacing: 0.6 },
  subtitle: { color: COLORS.secondary, fontSize: 11, marginTop: 2 },
  backButton: {
    width: 36, height: 36, borderRadius: 18, backgroundColor: COLORS.surface,
    alignItems: 'center', justifyContent: 'center', borderWidth: 1, borderColor: COLORS.border,
  },
});
