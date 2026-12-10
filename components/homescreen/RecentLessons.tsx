import { COLORS, RADIUS } from '@/constants/ui';
import { Ionicons } from '@expo/vector-icons';
import { StyleSheet, Text, TouchableOpacity, View } from 'react-native';

// Created fake lessons for now, will change after coding the backend and personalizing the dashboard more 
const lessons = [
  { title: 'Cell Biology', detail: 'Biology · 2 days ago', progress: 0.65, icon: 'leaf-outline' as const, tint: '#E5F0E7' },
  { title: 'The French Revolution', detail: 'History · Last week', progress: 0.3, icon: 'book-outline' as const, tint: '#F6EBDD' },
];

export function RecentLessons({ onOpen }: { onOpen: (title: string) => void }) {
  return (
    <View style={{ gap: 11 }}>
      {lessons.map((lesson) => (
        <TouchableOpacity key={lesson.title} activeOpacity={0.8} onPress={() => onOpen(lesson.title)} style={styles.card}>
          <View style={[styles.icon, { backgroundColor: lesson.tint }]}>
            <Ionicons name={lesson.icon} size={21} color={COLORS.forest} />
          </View>
          <View style={styles.content}>
            <View style={styles.titleRow}>
              <Text style={styles.title}>{lesson.title}</Text>
              <Ionicons name="chevron-forward" size={17} color={COLORS.muted} />
            </View>
            <Text style={styles.detail}>{lesson.detail}</Text>
            <View style={styles.progressTrack}><View style={[styles.progressFill, { width: `${lesson.progress * 100}%` }]} /></View>
            <Text style={styles.progressText}>{Math.round(lesson.progress * 100)}% explored</Text>
          </View>
        </TouchableOpacity>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  card: { backgroundColor: COLORS.surface, borderRadius: RADIUS.lg, borderWidth: 1, borderColor: COLORS.border, padding: 14, flexDirection: 'row', gap: 12, alignItems: 'center' },
  icon: { width: 43, height: 43, borderRadius: 14, alignItems: 'center', justifyContent: 'center' },
  content: { flex: 1, gap: 5 },
  titleRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  title: { color: COLORS.text, fontSize: 14, fontWeight: '800' },
  detail: { color: COLORS.secondary, fontSize: 11 },
  progressTrack: { height: 5, borderRadius: 5, backgroundColor: COLORS.sageLight, overflow: 'hidden', marginTop: 3 },
  progressFill: { height: 5, borderRadius: 5, backgroundColor: '#5F9272' },
  progressText: { color: COLORS.muted, fontSize: 10 },
});
