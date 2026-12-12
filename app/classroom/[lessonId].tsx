import { TutorStatus } from '@/components/classroom/TutorStatus';
import { Whiteboard } from '@/components/classroom/Whiteboard';
import { AppHeader } from '@/components/shared/AppHeader';
import { API_URL, createClassroomSocket, type RecallLesson, type WhiteboardBlock } from '@/constants/api';
import { COLORS } from '@/constants/ui';
import { useLocalSearchParams, useRouter } from 'expo-router';
import * as Speech from 'expo-speech';
import { ComponentRef, useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

type Status = 'speaking' | 'paused';
const wait = (ms: number) => new Promise<void>(resolve => setTimeout(resolve, ms));

export default function ClassroomScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{ lessonId?: string }>();
  const lessonId = typeof params.lessonId === 'string' ? params.lessonId : '';
  const [lesson, setLesson] = useState<RecallLesson | null>(null);
  const [boardBlocks, setBoardBlocks] = useState<WhiteboardBlock[]>([]);
  const [status, setStatus] = useState<Status>('paused');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [connected, setConnected] = useState(false);
  const [finished, setFinished] = useState(false);
  const socketRef = useRef<WebSocket | null>(null);
  const runTokenRef = useRef(0);
  const pausedRef = useRef(false);
  const boardStepIdsRef = useRef<Set<string>>(new Set());
  const activeStepIdRef = useRef('');
  const scrollRef = useRef<ComponentRef<typeof ScrollView>>(null);

  const send = useCallback((type: string, extra: Record<string, unknown> = {}) => {
    if (socketRef.current?.readyState === WebSocket.OPEN) socketRef.current.send(JSON.stringify({ type, ...extra }));
  }, []);

  const animateBoardAction = useCallback(async (stepId: string, block: WhiteboardBlock, token: number) => {
    if (boardStepIdsRef.current.has(stepId)) return;
    boardStepIdsRef.current.add(stepId);
    if (block.type === 'diagram') {
      setBoardBlocks(current => [...current, { ...block, elements: [] }]);
      for (const element of block.elements) {
        if (runTokenRef.current !== token || pausedRef.current) return;
        // MIMIC drawing/writing in real time by having elements appear once at a time (gradually)
        await wait(element.kind === 'line' ? 430 : element.kind === 'arrow' ? 520 : 260);
        setBoardBlocks(current => current.map(item => item.type === 'diagram' && item.title === block.title
          ? { ...item, elements: [...item.elements, element] } : item));
      }
      return;
    }
    if (block.type === 'bullet_list') {
      setBoardBlocks(current => [...current, { type: 'bullet_list', items: [] }]);
      for (let itemIndex = 0; itemIndex < block.items.length; itemIndex++) {
        const item = block.items[itemIndex];
        if (runTokenRef.current !== token || pausedRef.current) return;
        const stride = Math.max(1, Math.ceil(item.length / 24));
        for (let index = stride; index <= item.length; index += stride) {
          if (runTokenRef.current !== token || pausedRef.current) return;
          const partial = item.slice(0, index);
          setBoardBlocks(current => {
            const copy = [...current];
            const last = copy[copy.length - 1];
            if (last?.type === 'bullet_list') {
              const items = [...last.items.slice(0, itemIndex), partial];
              copy[copy.length - 1] = { type: 'bullet_list', items };
            }
            return copy;
          });
          await wait(34);
        }
        setBoardBlocks(current => {
          const copy = [...current]; const last = copy[copy.length - 1];
          if (last?.type === 'bullet_list') {
            const items = [...last.items.slice(0, itemIndex), item];
            copy[copy.length - 1] = { type: 'bullet_list', items };
          }
          return copy;
        });
        await wait(110);
      }
      return;
    }
    const text = 'text' in block ? block.text : '';
    if (text && ['paragraph', 'heading', 'equation', 'highlight'].includes(block.type)) {
      const empty = { ...block, text: '' } as WhiteboardBlock;
      setBoardBlocks(current => [...current, empty]);
      const stride = Math.max(1, Math.ceil(text.length / 58));
      for (let index = stride; index <= text.length; index += stride) {
        if (runTokenRef.current !== token || pausedRef.current) return;
        const partial = { ...block, text: text.slice(0, index) } as WhiteboardBlock;
        setBoardBlocks(current => {
          const copy = [...current];
          copy[copy.length - 1] = partial;
          return copy;
        });
        await wait(70);
      }
      setBoardBlocks(current => {
        const copy = [...current];
        copy[copy.length - 1] = block;
        return copy;
      });
    } else {
      await wait(140);
      if (runTokenRef.current === token && !pausedRef.current) setBoardBlocks(current => [...current, block]);
    }
    scrollRef.current?.scrollToEnd({ animated: true });
  }, []);

  const runTeachingStep = useCallback(async (step: any) => {
    const token = ++runTokenRef.current;
    const stepId = String(step.id);
    activeStepIdRef.current = stepId;
    pausedRef.current = false;
    setStatus('speaking');
    const boardPromise = animateBoardAction(stepId, step.board as WhiteboardBlock, token);
    const narration = String(step.narration || '').trim();
    const speechPromise = new Promise<void>(resolve => {
      if (!narration) { resolve(); return; }
      Speech.speak(narration, {
        rate: 0.88, pitch: 1.0, volume: 1,
        onDone: resolve, onStopped: resolve, onError: () => resolve(),
      });
    });
    await Promise.all([boardPromise, speechPromise]);
    if (runTokenRef.current === token && !pausedRef.current) { activeStepIdRef.current = ''; send('step_completed', { step_id: stepId }); }
  }, [animateBoardAction, send]);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        if (!lessonId) throw new Error('No lesson ID was provided.');
        const response = await fetch(`${API_URL}/api/lessons/${encodeURIComponent(lessonId)}`);
        const payload = await response.json().catch(() => null);
        if (!response.ok) throw new Error(payload?.detail || 'Could not load this lesson.');
        if (active) setLesson(payload as RecallLesson);
      } catch (err) { if (active) setError(err instanceof Error ? err.message : 'Could not load this lesson.'); }
      finally { if (active) setLoading(false); }
    }
    load();
    return () => { active = false; runTokenRef.current++; Speech.stop(); socketRef.current?.close(); };
  }, [lessonId]);

  useEffect(() => {
    if (!lesson || !lessonId) return;
    let socket: WebSocket;
    let retryTimer: ReturnType<typeof setTimeout> | undefined;
    let stopped = false;
    let retryCount = 0;
    const connect = () => {
      if (stopped) return;
      socket = createClassroomSocket(lessonId); socketRef.current = socket;
      socket.onopen = () => { retryCount = 0; boardStepIdsRef.current.clear(); activeStepIdRef.current = ''; setConnected(true); socket.send(JSON.stringify({ type: 'start_lesson' })); };
      socket.onmessage = event => {
        let message: any; try { message = JSON.parse(event.data); } catch { return; }
        if (message.type === 'connection_ready') setConnected(true);
        if (message.type === 'board_restore') setBoardBlocks(message.blocks || []);
        if (message.type === 'teaching_step') runTeachingStep(message.step);
        if (message.type === 'tutor_status') setStatus(message.status === 'paused' ? 'paused' : 'speaking');
        if (message.type === 'lesson_finished') { setFinished(true); setStatus('paused'); Speech.stop(); }
        if (message.type === 'error') setError(message.message || 'Classroom error.');
      };
      socket.onclose = () => {
        runTokenRef.current++; Speech.stop(); activeStepIdRef.current = ''; boardStepIdsRef.current.clear();
        setConnected(false);
        if (!stopped && retryCount < 8) { retryCount += 1; retryTimer = setTimeout(connect, Math.min(1000 * 2 ** retryCount, 10000)); }
      };
      socket.onerror = () => setConnected(false);
    };
    connect();
    return () => { stopped = true; if (retryTimer) clearTimeout(retryTimer); socket?.close(); };
  }, [lesson, lessonId, runTeachingStep]);

  function cancelCurrentBeat() {
    const activeId = activeStepIdRef.current;
    if (activeId) { boardStepIdsRef.current.delete(activeId); setBoardBlocks(current => current.slice(0, -1)); activeStepIdRef.current = ''; }
  }
  function togglePlayback() {
    if (status === 'speaking') {
      pausedRef.current = true; runTokenRef.current++; Speech.stop(); cancelCurrentBeat(); setStatus('paused'); send('pause_lesson');
    } else {
      pausedRef.current = false; setStatus('speaking'); send('resume_lesson');
    }
  }

  return <SafeAreaView style={styles.safe} edges={['top']}>
    <ScrollView ref={scrollRef} contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
      <AppHeader
        title="CLASSROOM"
        subtitle="LIVE TEACHING"
        onBack={() => {
          Speech.stop();
          socketRef.current?.close();
          router.replace('/');
        }}
      />
      {loading ? <View style={styles.center}><ActivityIndicator color={COLORS.forest}/><Text style={styles.muted}>Preparing the classroom…</Text></View>
      : error ? <View style={styles.card}><Text style={styles.heading}>Couldn't open this lesson</Text><Text style={styles.muted}>{error}</Text></View>
      : lesson ? <>
        <View style={styles.connection}><View style={[styles.dot, { backgroundColor: connected ? '#4C966A' : '#C58A46' }]}/><Text style={styles.muted}>{connected ? 'Working live' : 'Reconnecting…'}</Text></View>
        <TutorStatus status={status}/>
        <Whiteboard blocks={boardBlocks}/>
        <TouchableOpacity style={styles.primary} onPress={togglePlayback}>
          <Text style={styles.primaryText}>
            {status === 'speaking' ? 'Pause teaching' : 'Resume teaching'}
          </Text>
        </TouchableOpacity>

        {finished && (
          <View style={styles.complete}>
            <Text style={styles.completeTitle}>Lesson complete!</Text>
          </View>
        )}
        
      </> : <Text style={styles.muted}>.</Text>}
    </ScrollView>
  </SafeAreaView>;
}

const styles = StyleSheet.create({
  safe:{flex:1,backgroundColor:COLORS.background}, content:{padding:18,paddingTop:8,paddingBottom:32,gap:15,flexGrow:1}, center:{padding:40,alignItems:'center',gap:12}, muted:{color:COLORS.secondary,fontSize:12,lineHeight:19}, intro:{gap:5,marginTop:8}, kicker:{color:'#789183',fontSize:9,fontWeight:'900',letterSpacing:1.2}, title:{color:COLORS.text,fontSize:23,fontWeight:'800'}, connection:{flexDirection:'row',alignItems:'center',gap:8},dot:{width:8,height:8,borderRadius:8}, card:{backgroundColor:COLORS.surface,borderRadius:14,padding:15,gap:8,borderWidth:1,borderColor:COLORS.border}, heading:{fontSize:17,fontWeight:'800',color:COLORS.text}, body:{fontSize:13,lineHeight:20,color:COLORS.text}, askCard:{backgroundColor:COLORS.surface,borderRadius:14,padding:14,gap:9},input:{backgroundColor:'#FFFEFA',borderWidth:1,borderColor:'#D7E2D8',borderRadius:10,padding:12,minHeight:44,color:COLORS.text,fontSize:13},primary:{backgroundColor:COLORS.forest,minHeight:47,borderRadius:13,alignItems:'center',justifyContent:'center',paddingHorizontal:16},primaryText:{color:'#FFFFFF',fontWeight:'800',fontSize:13},secondary:{backgroundColor:'#E3EDE4',minHeight:42,borderRadius:11,alignItems:'center',justifyContent:'center',paddingHorizontal:15},secondaryText:{color:COLORS.forest,fontWeight:'800',fontSize:12},actions:{flexDirection:'row',gap:9},checkpoint:{backgroundColor:'#EAF2EC',borderRadius:15,padding:15,gap:10},checkpointText:{fontSize:14,lineHeight:21,fontWeight:'700',color:COLORS.text},complete:{backgroundColor:COLORS.surface,borderRadius:14,padding:18,gap:6},completeTitle:{fontSize:18,fontWeight:'800',color:COLORS.forest},footnote:{fontSize:9,lineHeight:14,color:COLORS.muted,textAlign:'center'}
});
