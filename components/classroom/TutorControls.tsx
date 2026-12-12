import { Ionicons } from '@expo/vector-icons';
import { StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { COLORS } from '@/constants/ui';

type Props = { playing: boolean; onPlayPause: () => void; onAsk: () => void; onQuiz: () => void };

export function TutorControls({ playing, onPlayPause, onAsk, onQuiz }: Props) {
  return (
    <View style={styles.wrap}>
      <View style={styles.row}>
        <TouchableOpacity onPress={onPlayPause} style={styles.playButton} activeOpacity={0.8}>
          <Ionicons name={playing ? 'pause' : 'play'} size={19} color="#FFFFFF" />
          <Text style={styles.playText}>{playing ? 'Pause lesson' : 'Resume lesson'}</Text>
        </TouchableOpacity>
        <TouchableOpacity onPress={onAsk} style={styles.iconButton} activeOpacity={0.8}>
          <Ionicons name="chatbubble-ellipses-outline" size={20} color={COLORS.forest} />
        </TouchableOpacity>
        <TouchableOpacity onPress={onQuiz} style={styles.iconButton} activeOpacity={0.8}>
          <Ionicons name="help-circle-outline" size={21} color={COLORS.forest} />
        </TouchableOpacity>
      </View>
      <Text style={styles.hint}>You can pause or ask a question whenever you need.</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { gap: 9 },
  row: { flexDirection: 'row', gap: 9 },
  playButton: { flex: 1, height: 51, borderRadius: 15, backgroundColor: COLORS.forest, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 9 },
  playText: { color: '#FFFFFF', fontSize: 13, fontWeight: '800' },
  iconButton: { width: 51, height: 51, borderRadius: 15, backgroundColor: COLORS.sageLight, alignItems: 'center', justifyContent: 'center', borderWidth: 1, borderColor: COLORS.border },
  hint: { color: COLORS.muted, fontSize: 10, textAlign: 'center' },
});
