import { Ionicons } from '@expo/vector-icons';
import { StyleSheet, Text, View } from 'react-native';
import { COLORS } from '@/constants/ui';

type Props = { icon: keyof typeof Ionicons.glyphMap; title: string; description: string };

export function EmptyState({ icon, title, description }: Props) {
  return (
    <View style={styles.wrap}>
      <View style={styles.iconCircle}><Ionicons name={icon} size={27} color={COLORS.forest} /></View>
      <Text style={styles.title}>{title}</Text>
      <Text style={styles.description}>{description}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { alignItems: 'center', padding: 28, gap: 9 },
  iconCircle: { width: 62, height: 62, borderRadius: 31, backgroundColor: COLORS.sageLight, alignItems: 'center', justifyContent: 'center' },
  title: { color: COLORS.text, fontSize: 16, fontWeight: '800' },
  description: { color: COLORS.secondary, fontSize: 13, lineHeight: 19, textAlign: 'center', maxWidth: 250 },
});
