import { Ionicons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';
import { ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { LearningStats } from '@/components/homescreen/LearningStats';
import { RecentLessons } from '@/components/homescreen/RecentLessons';
import { WelcomeCard } from '@/components/homescreen/WelcomeCard';
import { AppHeader } from '@/components/shared/AppHeader';
import { SectionHeader } from '@/components/shared/SectionHeader';
import { COLORS } from '@/constants/ui';

export default function HomeScreen() {
  const router = useRouter();

  return (
    <SafeAreaView style={styles.safe} edges={['top']}>
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <AppHeader
          right={
            <TouchableOpacity style={styles.avatar} onPress={() => router.push('/profile')} activeOpacity={0.8}>
              <Ionicons name="person-outline" size={18} color={COLORS.forest} />
            </TouchableOpacity>
          }
        />
        <View style={styles.greeting}>
          <Text style={styles.eyebrow}>DASHBOARD</Text>
          {/*LATER, add dynamic changes to Student's name (after coding the login) ************ */}
          <Text style={styles.heading}>Hello, Student1! <Text style={styles.wave}>✳</Text></Text>
        </View>

        <WelcomeCard onPress={() => router.push('/upload')} />


        {/* Finish implementing this later!!**** */}
        <View style={styles.section}>
          <SectionHeader title="Pick up where you left off" action="See all" onAction={() => router.push('/library')} />
          <RecentLessons onOpen={(title) => router.push({ pathname: '/classroom/[lessonId]', params: { lessonId: 'demo', title } })} /> 
        </View> 

        {/* Finish implementing this later!!****** */}
        <View style={styles.section}>
          <SectionHeader title="Your progress" />
          <LearningStats />
        </View>  
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: COLORS.background },
  content: { paddingHorizontal: 20, paddingTop: 8, paddingBottom: 28, gap: 23 },
  avatar: { width: 39, height: 39, borderRadius: 20, backgroundColor: COLORS.sage, alignItems: 'center', justifyContent: 'center', borderWidth: 1, borderColor: COLORS.border },
  greeting: { gap: 5, marginTop: 5 },
  eyebrow: { color: COLORS.secondary, fontSize: 9, fontWeight: '800', letterSpacing: 1.15 },
  heading: { color: COLORS.text, fontSize: 29, fontWeight: '800', letterSpacing: -0.8 },
  wave: { color: '#D39A5C' },
  subheading: { color: COLORS.secondary, fontSize: 13 },
  section: { gap: 12 },
  tip: { flexDirection: 'row', gap: 11, backgroundColor: '#EAF1E8', borderRadius: 17, padding: 14, alignItems: 'flex-start' },
  tipIcon: { width: 34, height: 34, borderRadius: 12, backgroundColor: '#DCE9D9', alignItems: 'center', justifyContent: 'center' },
  tipTitle: { color: COLORS.forestDark, fontSize: 12, fontWeight: '800' },
  tipText: { color: COLORS.secondary, fontSize: 11, lineHeight: 16 },
});
