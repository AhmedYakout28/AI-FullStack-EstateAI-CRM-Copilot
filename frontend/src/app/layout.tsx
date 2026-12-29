import type {Metadata} from 'next';import AuthGate from '@/components/AuthGate';import AppShell from '@/components/AppShell';import './globals.css';
export const metadata:Metadata={title:'EstateAI — Real Estate Operating System',description:'AI-native Alexandria resale real estate CRM'};
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="ar" dir="rtl"><body><AuthGate><AppShell>{children}</AppShell></AuthGate></body></html>}
