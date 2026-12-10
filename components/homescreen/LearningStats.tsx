import { COLORS, RADIUS } from '@/constants/ui';
import { Ionicons } from '@expo/vector-icons';
import { StyleSheet, Text, View } from 'react-native';

// Will code stats feature later **** this is a starter version until we incorporate login and personalize the dashboard further
const stats = [
  { value: '14', label: 'Lessons finished', icon: 'checkmark-circle-outline' as const, tint: '#E5F0E7' },
  { value: '5 days', label: 'Current streak', icon: 'flame-outline' as const, tint: '#F8EBDD' },
];

export function LearningStats() {
  return (
    <View style={styles.row}>
      {stats.map((item) => (
        <View key={item.label} style={styles.card}>
          <View style={[styles.icon, { backgroundColor: item.tint }]}><Ionicons name={item.icon} size={18} color={COLORS.forest} /></View>
          <Text style={styles.value}>{item.value}</Text>
          <Text style={styles.label}>{item.label}</Text>
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', gap: 11 },
  card: { flex: 1, backgroundColor: COLORS.surface, borderRadius: RADIUS.lg, borderWidth: 1, borderColor: COLORS.border, padding: 14, gap: 5 },
  icon: { width: 32, height: 32, borderRadius: 11, alignItems: 'center', justifyContent: 'center', marginBottom: 4 },
  value: { color: COLORS.text, fontSize: 21, fontWeight: '800' },
  label: { color: COLORS.secondary, fontSize: 11 },
});
