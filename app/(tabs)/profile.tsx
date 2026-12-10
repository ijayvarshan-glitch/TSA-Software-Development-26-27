import { AppHeader } from '@/components/shared/AppHeader';
import { COLORS, RADIUS } from '@/constants/ui';
import { Ionicons } from '@expo/vector-icons';
import { ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

// useful for if in the future, we add notifications as part of the app?
const rows = [
  { icon: 'color-palette-outline' as const, title: 'Appearance', detail: 'Theme and display' },
];

// for now, user stats are hard-coded - MUST CHANGE LATER
export default function ProfileScreen() {
  return (
    <SafeAreaView style={styles.safe} edges={['top']}>
      <ScrollView contentContainerStyle={styles.content}>
        <AppHeader subtitle="YOUR LEARNING PROFILE" />
        {/* must change after coding login etc **********  */}
        <View style={styles.profileCard}>
          <View style={styles.avatar}><Ionicons name="person" size={29} color={COLORS.forest} /></View>
          <Text style={styles.name}>Student1</Text>
          <View style={styles.stats}>
            <View style={styles.stat}><Text style={styles.statValue}>14</Text><Text style={styles.statLabel}>Lessons</Text></View>
            <View style={styles.divider} />
            <View style={styles.stat}><Text style={styles.statValue}>5</Text><Text style={styles.statLabel}>Day streak</Text></View>
            <View style={styles.divider} />
            <View style={styles.stat}><Text style={styles.statValue}>8.5h</Text><Text style={styles.statLabel}>Learning</Text></View>
          </View>
        </View>
        <Text style={styles.section}>PREFERENCES</Text>
        <View style={styles.menu}>
          {rows.map((row) => (
            <TouchableOpacity key={row.title} style={styles.menuRow} activeOpacity={0.7} onPress={() => {}}>
              <View style={styles.menuIcon}><Ionicons name={row.icon} size={19} color={COLORS.forest} /></View>
              <View style={{ flex: 1, gap: 3 }}><Text style={styles.menuTitle}>{row.title}</Text><Text style={styles.menuDetail}>{row.detail}</Text></View>
              <Ionicons name="chevron-forward" size={17} color={COLORS.muted} />
            </TouchableOpacity>
          ))}
        </View>
        <Text style={styles.footer}>RECALL · LEARN AT YOUR OWN PACE</Text>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: COLORS.background },
  content: { padding: 20, paddingTop: 8, paddingBottom: 35, gap: 20 },
  profileCard: { backgroundColor: COLORS.surface, borderRadius: RADIUS.xl, borderWidth: 1, borderColor: COLORS.border, padding: 22, alignItems: 'center', gap: 7, marginTop: 6 },
  avatar: { width: 68, height: 68, borderRadius: 34, backgroundColor: COLORS.sage, alignItems: 'center', justifyContent: 'center', marginBottom: 4 },
  name: { color: COLORS.text, fontSize: 18, fontWeight: '800' },
  caption: { color: COLORS.secondary, fontSize: 12 },
  stats: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-around', width: '100%', marginTop: 17, paddingTop: 15, borderTopWidth: 1, borderTopColor: COLORS.border },
  stat: { alignItems: 'center', gap: 3, flex: 1 },
  statValue: { color: COLORS.forest, fontSize: 18, fontWeight: '800' },
  statLabel: { color: COLORS.secondary, fontSize: 10 },
  divider: { width: 1, height: 28, backgroundColor: COLORS.border },
  section: { color: COLORS.muted, fontSize: 10, fontWeight: '800', letterSpacing: 1 },
  menu: { backgroundColor: COLORS.surface, borderRadius: 18, borderWidth: 1, borderColor: COLORS.border, paddingHorizontal: 13 },
  menuRow: { flexDirection: 'row', alignItems: 'center', gap: 12, paddingVertical: 14, borderBottomWidth: 1, borderBottomColor: '#EEF2EE' },
  menuIcon: { width: 36, height: 36, borderRadius: 12, backgroundColor: COLORS.sageLight, alignItems: 'center', justifyContent: 'center' },
  menuTitle: { color: COLORS.text, fontSize: 13, fontWeight: '700' },
  menuDetail: { color: COLORS.secondary, fontSize: 10 },
  footer: { textAlign: 'center', color: COLORS.muted, fontSize: 9, fontWeight: '700', letterSpacing: 1, marginTop: 8 },
});
