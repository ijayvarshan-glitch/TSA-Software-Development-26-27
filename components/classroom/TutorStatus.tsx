import { COLORS } from '@/constants/ui';
import { Ionicons } from '@expo/vector-icons';
import { StyleSheet, Text, View } from 'react-native';
type Props = { status: 'speaking' | 'paused' };
export function TutorStatus({ status }: Props) {
  const playing = status === 'speaking';
  return <View style={styles.row}>
    <View style={styles.icon}><Ionicons name={playing ? 'volume-high' : 'pause'} size={16} color={COLORS.forest}/></View>
    <Text style={styles.label}>{playing ? 'Teaching in progress' : 'Teaching paused'}</Text>
    {playing && <View style={styles.dots}><View/><View/><View/></View>}
  </View>;
}
const styles=StyleSheet.create({row:{flexDirection:'row',alignItems:'center',gap:9,backgroundColor:COLORS.sageLight,borderRadius:14,padding:12},icon:{width:30,height:30,borderRadius:10,backgroundColor:COLORS.sage,alignItems:'center',justifyContent:'center'},label:{color:COLORS.forestDark,fontSize:12,fontWeight:'700',flex:1},dots:{flexDirection:'row',gap:3},});
