import { AppHeader } from '@/components/shared/AppHeader';
import { EmptyState } from '@/components/shared/EmptyState';
import { COLORS, RADIUS } from '@/constants/ui';
import { Ionicons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';
import { ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

const materials = [
  { title: 'Cell Biology', type: 'PDF · Biology', date: 'Added recently', icon: 'leaf-outline' as const, color: '#E5F0E7' },
  { title: 'The French Revolution', type: 'Lesson · History', date: 'Last week', icon: 'library-outline' as const, color: '#F6EBDD' },
];

export default function LibraryScreen() {
  const router = useRouter();
  return (
    <SafeAreaView style={styles.safe} edges={['top']}>
      <ScrollView contentContainerStyle={styles.content}>
        <AppHeader subtitle="YOUR MATERIALS" />
        <View style={styles.intro}>
          <Text style={styles.heading}>Your library</Text>
          <Text style={styles.sub}>Access all of your study materials!</Text>
        </View>
        <TouchableOpacity style={styles.addCard} onPress={() => router.push('/upload')} activeOpacity={0.85}>
          <View style={styles.addIcon}><Ionicons name="add" size={23} color="#FFFFFF" /></View>
          <View style={{ flex: 1, gap: 3 }}>
            <Text style={styles.addTitle}>Add new lesson</Text>
            <Text style={styles.addSub}>Upload a PDF, document, or lecture slides</Text>
          </View>
          <Ionicons name="chevron-forward" size={18} color={COLORS.secondary} />
        </TouchableOpacity>
        <Text style={styles.sectionTitle}>RECENT LESSONS</Text>
        {materials.map((item) => (
          <TouchableOpacity key={item.title} style={styles.item} onPress={() => router.push({ pathname: '/classroom/[lessonId]', params: { lessonId: 'demo', title: item.title } })} activeOpacity={0.8}>
            <View style={[styles.fileIcon, { backgroundColor: item.color }]}><Ionicons name={item.icon} size={22} color={COLORS.forest} /></View>
            <View style={{ flex: 1, gap: 3 }}>
              <Text style={styles.itemTitle}>{item.title}</Text>
              <Text style={styles.itemSub}>{item.type} · {item.date}</Text>
            </View>
            <Ionicons name="ellipsis-horizontal" size={19} color={COLORS.muted} />
          </TouchableOpacity>
        ))}
        <View style={styles.note}>
          <EmptyState icon="library-outline" title="Organization is key!" description="Your uploaded files and completed lessons will show up here for easy access." />
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: COLORS.background },
  content: { padding: 20, paddingTop: 8, paddingBottom: 30, gap: 20 },
  intro: { gap: 5, marginTop: 6 },
  heading: { color: COLORS.text, fontSize: 29, fontWeight: '800', letterSpacing: -0.7 },
  sub: { color: COLORS.secondary, fontSize: 13, lineHeight: 19 },
  addCard: { backgroundColor: COLORS.forest, borderRadius: RADIUS.lg, padding: 16, flexDirection: 'row', alignItems: 'center', gap: 12 },
  addIcon: { width: 40, height: 40, borderRadius: 13, backgroundColor: 'rgba(255,255,255,0.18)', alignItems: 'center', justifyContent: 'center' },
  addTitle: { color: '#FFFFFF', fontWeight: '800', fontSize: 13 },
  addSub: { color: '#D5E5D9', fontSize: 10 },
  sectionTitle: { color: COLORS.muted, fontSize: 10, fontWeight: '800', letterSpacing: 1 },
  item: { backgroundColor: COLORS.surface, borderRadius: 16, padding: 13, borderWidth: 1, borderColor: COLORS.border, flexDirection: 'row', alignItems: 'center', gap: 12 },
  fileIcon: { width: 44, height: 44, borderRadius: 14, alignItems: 'center', justifyContent: 'center' },
  itemTitle: { color: COLORS.text, fontSize: 13, fontWeight: '800' },
  itemSub: { color: COLORS.secondary, fontSize: 10 },
  note: { backgroundColor: '#EAF1E8', borderRadius: 18, marginTop: 4 },
});
