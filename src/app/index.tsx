// bringing in icons and React hooks
import { Ionicons } from '@expo/vector-icons';
import { useState } from 'react';
import {
  Alert,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import * as DocumentPicker from 'expo-document-picker';

// custom component from project folder
import { AnimatedIcon } from '@/components/animated-icon';
import { MaxContentWidth } from '@/constants/theme';

export default function HomeScreen() {
  // tracks selected file state
  const [hasFile, setHasFile] = useState(false);
  const [fileName, setFileName] = useState('');

  // simulates selecting a study file
  function handleSelectFile() {
    setHasFile(true);
    setFileName('Cell_Biology_Lecture_04.pdf');
  }

  // resets the selected file
  function handleClearFile() {
    setHasFile(false);
    setFileName('');
  }

  // triggers summary generation
  function handleGenerate() {
    if (!hasFile) {
      Alert.alert('No file attached', 'Please tap the upload area to choose a file first.');
      return;
    }
    Alert.alert('Success', `Generated smart notes for ${fileName}!`);
  }

  // opens profile modal or alert
  function handleProfileTap() {
    Alert.alert('Study Profile', 'Current Streak: 5 Days 🔥\nTotal Summaries: 14');
  }

  return (
    <SafeAreaView style={styles.screen}>
      <View style={styles.container}>
        {/* top navigation bar */}
        <View style={styles.header}>
          <View style={styles.brandGroup}>
            <View style={styles.statusDot} />
            <Text style={styles.appName}>RECALL</Text>
          </View>
          <TouchableOpacity style={styles.profileButton} onPress={handleProfileTap} activeOpacity={0.8}>
            <Ionicons name="person-outline" size={18} color="#2b4c3f" />
          </TouchableOpacity>
        </View>

        {/* main greeting and subtext */}
        <View style={styles.heroSection}>
          <AnimatedIcon />
          <Text style={styles.heading}>What are we learning today?</Text>
          <Text style={styles.subHeading}>
            Drop your class material below to instantly extract key terms and summaries.
          </Text>
        </View>

        {/* file upload card */}
        <View style={styles.card}>
          <View style={styles.cardTopRow}>
            <Text style={styles.cardLabel}>SOURCE MATERIAL</Text>
            {hasFile && (
              <TouchableOpacity onPress={handleClearFile}>
                <Text style={styles.clearText}>Remove</Text>
              </TouchableOpacity>
            )}
          </View>

          <TouchableOpacity
            style={[styles.dropZone, hasFile && styles.dropZoneActive]}
            onPress={handleSelectFile}
            activeOpacity={0.8}
          >
            <View style={styles.iconWrapper}>
              <Ionicons
                name={hasFile ? 'document-text' : 'cloud-upload-outline'}
                size={22}
                color={hasFile ? '#2b4c3f' : '#6b8e7b'}
              />
            </View>
            <Text style={styles.dropTitle} numberOfLines={1}>
              {hasFile ? fileName : 'Tap to upload PDF, Word, or photo'}
            </Text>
            <Text style={styles.dropSubtitle}>
              {hasFile ? 'Ready to parse' : 'Supports files up to 50MB'}
            </Text>
          </TouchableOpacity>

          <TouchableOpacity
            style={styles.actionButton}
            onPress={handleGenerate}
            activeOpacity={0.85}
          >
            <Text style={styles.actionButtonText}>Start Lesson!</Text>
            <Ionicons name="arrow-forward" size={16} color="#ffffff" />
          </TouchableOpacity>
        </View>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: '#f1f7f3',
  },
  container: {
    flex: 1,
    width: '100%',
    maxWidth: MaxContentWidth,
    alignSelf: 'center',
    paddingHorizontal: 20,
    paddingTop: 8,
    paddingBottom: 24,
    justifyContent: 'space-between',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  brandGroup: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  statusDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: '#3b6e54',
  },
  appName: {
    fontSize: 18,
    fontWeight: '700',
    color: '#1e382d',
    letterSpacing: -0.3,
  },
  profileButton: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: '#e3eee6',
    alignItems: 'center',
    justifyContent: 'center',
    borderWidth: 1,
    borderColor: '#cce0d2',
  },
  heroSection: {
    alignItems: 'center',
    gap: 6,
    paddingHorizontal: 10,
  },
  heading: {
    fontSize: 24,
    fontWeight: '700',
    color: '#1e382d',
    textAlign: 'center',
    letterSpacing: -0.4,
  },
  subHeading: {
    fontSize: 13,
    color: '#527363',
    textAlign: 'center',
    lineHeight: 18,
  },
  card: {
    backgroundColor: '#ffffff',
    borderRadius: 20,
    padding: 20,
    borderWidth: 1,
    borderColor: '#d5e6db',
    shadowColor: '#1e382d',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.04,
    shadowRadius: 10,
    elevation: 2,
    gap: 14,
  },
  cardTopRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  cardLabel: {
    fontSize: 11,
    fontWeight: '700',
    color: '#6b8e7b',
    letterSpacing: 0.8,
  },
  clearText: {
    fontSize: 12,
    fontWeight: '600',
    color: '#c94a4a',
  },
  dropZone: {
    height: 150,
    backgroundColor: '#f7faf8',
    borderRadius: 14,
    borderWidth: 1.5,
    borderStyle: 'dashed',
    borderColor: '#b8d1c1',
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 16,
    gap: 6,
  },
  dropZoneActive: {
    backgroundColor: '#edf5f0',
    borderColor: '#3b6e54',
    borderStyle: 'solid',
  },
  iconWrapper: {
    width: 42,
    height: 42,
    borderRadius: 21,
    backgroundColor: '#e3eee6',
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 2,
  },
  dropTitle: {
    fontSize: 14,
    fontWeight: '600',
    color: '#1e382d',
    textAlign: 'center',
  },
  dropSubtitle: {
    fontSize: 11,
    color: '#6b8e7b',
  },
  actionButton: {
    backgroundColor: '#2b4c3f',
    paddingVertical: 14,
    borderRadius: 12,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
  },
  actionButtonText: {
    color: '#ffffff',
    fontSize: 15,
    fontWeight: '600',
  },
});