
import { AppHeader } from '@/components/shared/AppHeader';
import { uploadPdf } from '@/constants/api';
import { COLORS, RADIUS } from '@/constants/ui';
import { Ionicons } from '@expo/vector-icons';
import * as DocumentPicker from 'expo-document-picker';
import { useRouter } from 'expo-router';
import { useState } from 'react';
import {
  ActivityIndicator,
  Alert,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';

export default function UploadScreen() {
  const router = useRouter();
  const [file, setFile] = useState<DocumentPicker.DocumentPickerAsset | null>(null);
  const [uploading, setUploading] = useState(false);

  async function chooseFile() {
    try {
      const result = await DocumentPicker.getDocumentAsync({
        type: 'application/pdf',
        copyToCacheDirectory: true,
        multiple: false,
      });

      if (!result.canceled && result.assets?.[0]) {
        const selected = result.assets[0];

        if (!selected.name.toLowerCase().endsWith('.pdf')) {
          Alert.alert('PDF files only', 'Please choose a PDF.');
          return;
        }

        setFile(selected);
      }
    } catch {
      Alert.alert(
        "Couldn't open files",
        'Please try selecting your PDF again.'
      );
    }
  }

  async function startLesson() {
    if (!file) {
      Alert.alert('Choose a PDF first', 'Select a PDF to create a lesson.');
      return;
    }

    if (uploading) return;

    setUploading(true);

    try {
      const result = await uploadPdf({
        uri: file.uri,
        name: file.name,
        mimeType: file.mimeType,
      });

      router.replace({
        pathname: '/classroom/[lessonId]',
        params: {
          lessonId: result.lesson_id,
          title: result.lesson.title,
        },
      });
    } catch (error) {
      Alert.alert(
        "Couldn't create your lesson",
        error instanceof Error
          ? error.message
          : 'Please check your connection and try again.'
      );
    } finally {
      setUploading(false);
    }
  }

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.content}>
        <AppHeader
          title="NEW LESSON"
          subtitle="LET'S GET INTO IT"
          onBack={() => router.back()}
        />

        <View style={styles.intro}>
          <Text style={styles.heading}>Bring your notes.</Text>
          <Text style={styles.heading}>We'll take it from here!</Text>
          <Text style={styles.sub}>Upload a PDF to begin a lesson with your AI tutor!</Text>
        </View>

        <TouchableOpacity
          onPress={chooseFile}
          activeOpacity={0.8}
          disabled={uploading}
          style={[
            styles.dropZone,
            file && styles.dropZoneSelected,
          ]}
        >
          <View style={styles.uploadIcon}>
            <Ionicons
              name={file ? 'document-text' : 'cloud-upload-outline'}
              size={27}
              color={COLORS.forest}
            />
          </View>

          <Text style={styles.dropTitle}>
            {file ? file.name : 'Choose a PDF'}
          </Text>

          <Text style={styles.dropSub}>
            {file
              ? `${file.size
                  ? `${(file.size / 1024 / 1024).toFixed(1)} MB`
                  : 'File selected'} · Tap to change`
              : 'Text-based PDF · Maximum 20 MB'}
          </Text>

          <View style={styles.browse}>
            <Text style={styles.browseText}>
              {file ? 'Choose a different PDF' : 'Browse files'}
            </Text>
          </View>
        </TouchableOpacity>

        <View style={{ flex: 1 }} />

        <TouchableOpacity
          style={[
            styles.button,
            uploading && styles.buttonDisabled,
          ]}
          onPress={startLesson}
          activeOpacity={0.85}
          disabled={uploading}
        >
          {uploading ? (
            <ActivityIndicator color="#FFFFFF" />
          ) : (
            <>
              <Text style={styles.buttonText}>
                Create my lesson
              </Text>
              <Ionicons
                name="arrow-forward"
                size={17}
                color="#FFFFFF"
              />
            </>
          )}
        </TouchableOpacity>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: {
    flex: 1,
    backgroundColor: COLORS.background,
  },
  content: {
    flexGrow: 1,
    padding: 20,
    paddingTop: 8,
    paddingBottom: 26,
    gap: 25,
  },
  intro: {
    gap: 3,
    marginTop: 14,
  },
  heading: {
    color: COLORS.text,
    fontSize: 29,
    fontWeight: '800',
    letterSpacing: -0.8,
  },
  accent: {
    color: '#679477',
  },
  sub: {
    color: COLORS.secondary,
    fontSize: 13,
    lineHeight: 20,
    marginTop: 9,
    maxWidth: 320,
  },
  dropZone: {
    minHeight: 245,
    backgroundColor: COLORS.surface,
    borderRadius: RADIUS.xl,
    borderWidth: 1.5,
    borderStyle: 'dashed',
    borderColor: '#AFC9B7',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 22,
    gap: 10,
  },
  dropZoneSelected: {
    borderStyle: 'solid',
    backgroundColor: '#F8FBF8',
  },
  uploadIcon: {
    width: 58,
    height: 58,
    borderRadius: 20,
    backgroundColor: COLORS.sageLight,
    alignItems: 'center',
    justifyContent: 'center',
  },
  dropTitle: {
    color: COLORS.text,
    fontSize: 15,
    fontWeight: '800',
    textAlign: 'center',
  },
  dropSub: {
    color: COLORS.secondary,
    fontSize: 11,
    textAlign: 'center',
  },
  browse: {
    backgroundColor: COLORS.sageLight,
    paddingHorizontal: 17,
    paddingVertical: 10,
    borderRadius: 11,
    marginTop: 5,
  },
  browseText: {
    color: COLORS.forest,
    fontSize: 12,
    fontWeight: '800',
  },
  support: {
    gap: 11,
  },
  supportRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 9,
  },
  supportText: {
    color: COLORS.secondary,
    fontSize: 11,
    flex: 1,
    lineHeight: 16,
  },
  button: {
    backgroundColor: COLORS.forest,
    minHeight: 53,
    borderRadius: 15,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 10,
  },
  buttonDisabled: {
    opacity: 0.65,
  },
  buttonText: {
    color: '#FFFFFF',
    fontSize: 14,
    fontWeight: '800',
  },
});
