import { COLORS, RADIUS } from '@/constants/ui';
import { Ionicons } from '@expo/vector-icons';
import { StyleSheet, Text, TouchableOpacity, View } from 'react-native';

export function WelcomeCard({ onPress }: { onPress: () => void }) {
  return (
    <TouchableOpacity activeOpacity={0.9} onPress={onPress} style={styles.card}>

      <Text style={styles.heading}>Turn your notes into a quick lesson.</Text>
      <Text style={styles.body}>Upload a PDF, worksheet, or lecture slides to begin!</Text>
      <View style={styles.cta}>
        <Text style={styles.ctaText}>Start lesson</Text>
        <Ionicons name="arrow-forward" size={17} color={COLORS.forestDark} />
      </View>
      <View style={styles.orbitOne} />
      <View style={styles.orbitTwo} />
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  card: { backgroundColor: COLORS.forest, borderRadius: RADIUS.xl, padding: 21, overflow: 'hidden', minHeight: 238, justifyContent: 'space-between' },
  topLine: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  pill: { flexDirection: 'row', alignItems: 'center', gap: 7, backgroundColor: 'rgba(255,255,255,0.12)', paddingHorizontal: 10, paddingVertical: 7, borderRadius: 30 },
  pillText: { color: '#E4F0E7', fontSize: 9, fontWeight: '800', letterSpacing: 0.8 },
  heading: { color: '#FFFFFF', fontSize: 29, lineHeight: 34, fontWeight: '800', letterSpacing: -0.8, marginTop: 18 },
  body: { color: '#D6E6DA', fontSize: 13, lineHeight: 19, maxWidth: 260, marginTop: 8 },
  cta: { marginTop: 18, alignSelf: 'flex-start', backgroundColor: '#F4F7F2', borderRadius: 13, paddingHorizontal: 14, paddingVertical: 12, flexDirection: 'row', alignItems: 'center', gap: 14 },
  ctaText: { color: COLORS.forestDark, fontSize: 13, fontWeight: '800' },
  orbitOne: { position: 'absolute', width: 150, height: 150, borderRadius: 75, borderWidth: 1, borderColor: 'rgba(255,255,255,0.10)', right: -54, top: 52 },
  orbitTwo: { position: 'absolute', width: 105, height: 105, borderRadius: 53, borderWidth: 1, borderColor: 'rgba(255,255,255,0.10)', right: -31, top: 75 },
});
