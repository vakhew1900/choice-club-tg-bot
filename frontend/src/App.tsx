import { useState } from 'react';
import { DevUserBar } from './components/DevUserBar';
import { Text, TextVariant } from './components/ui/Text';

export function App() {
  const [profileVersion, setProfileVersion] = useState(0);

  return (
    <main key={profileVersion} className="min-h-screen max-w-xl mx-auto px-4 py-4">
      <DevUserBar onProfileChange={() => setProfileVersion((v) => v + 1)} />
      <Text as="h1" variant={TextVariant.TITLE}>
        Клуб выбора
      </Text>
    </main>
  );
}
