import { DarkTheme, DefaultTheme, ThemeProvider } from '@react-navigation/native';
import { Stack } from 'expo-router';
import * as SplashScreen from 'expo-splash-screen';
import { useEffect } from 'react';
import { useColorScheme } from 'react-native';

import { AnimatedSplashOverlay } from '../components/animated-icon';

void SplashScreen.preventAutoHideAsync();

export default function RootLayout() {
  const colorScheme = useColorScheme();

  useEffect(() => {
    // AnimatedSplashOverlay owns the visual intro. Hide the native splash
    // once the root navigator has mounted.
    void SplashScreen.hideAsync();
  }, []);

  return (
    <ThemeProvider value={colorScheme === 'dark' ? DarkTheme : DefaultTheme}>
      <AnimatedSplashOverlay />
      <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: '#F5F8F5' } }}>
        <Stack.Screen name="(tabs)" />
        <Stack.Screen name="upload/index" options={{ presentation: 'card' }} />
        <Stack.Screen name="classroom/[lessonId]" options={{ gestureEnabled: false }} />
      </Stack>
    </ThemeProvider>
  );
}
