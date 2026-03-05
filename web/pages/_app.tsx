import type { AppProps } from 'next/app';
import '@/styles/globals.css';
import { ToastProvider } from '@/components/Toast';
import { ThemeProvider } from '@/components/ThemeProvider';
import OnboardingTour from '@/components/OnboardingTour';

export default function App({ Component, pageProps }: AppProps) {
  return (
    <ThemeProvider>
      <ToastProvider>
        <Component {...pageProps} />
        <OnboardingTour />
      </ToastProvider>
    </ThemeProvider>
  );
}
