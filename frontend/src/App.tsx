import { useCallback, useEffect, useState } from 'react';
import { DevUserBar } from './components/DevUserBar';
import { syncTelegramBackButton } from './lib/telegram';
import { EventPage } from './pages/EventPage';
import { RoomPage } from './pages/RoomPage';
import { RoomSettingsPage } from './pages/RoomSettingsPage';
import { RoomsPage } from './pages/RoomsPage';

type Route =
  | { view: 'rooms' }
  | { view: 'room'; roomId: string }
  | { view: 'settings'; roomId: string }
  | { view: 'event'; roomId: string; eventId: string };

export function App() {
  const [route, setRoute] = useState<Route>({ view: 'rooms' });
  const [profileVersion, setProfileVersion] = useState(0);

  const handleBack = useCallback(() => {
    setRoute((current) => {
      if (current.view === 'event' || current.view === 'settings') {
        return { view: 'room', roomId: current.roomId };
      }
      return { view: 'rooms' };
    });
  }, []);

  useEffect(() => {
    return syncTelegramBackButton(route.view !== 'rooms', handleBack);
  }, [route.view, handleBack]);

  return (
    <main key={profileVersion} className="min-h-screen max-w-xl mx-auto px-4 py-4 pb-10">
      <DevUserBar
        onProfileChange={() => {
          setProfileVersion((v) => v + 1);
          setRoute({ view: 'rooms' });
        }}
      />

      {route.view === 'rooms' && (
        <RoomsPage onOpenRoom={(roomId) => setRoute({ view: 'room', roomId })} />
      )}

      {route.view === 'room' && (
        <RoomPage
          roomId={route.roomId}
          onBack={() => setRoute({ view: 'rooms' })}
          onOpenSettings={() => setRoute({ view: 'settings', roomId: route.roomId })}
          onOpenEvent={(eventId) => setRoute({ view: 'event', roomId: route.roomId, eventId })}
        />
      )}

      {route.view === 'settings' && (
        <RoomSettingsPage
          roomId={route.roomId}
          onBack={() => setRoute({ view: 'room', roomId: route.roomId })}
          onRoomExited={() => setRoute({ view: 'rooms' })}
        />
      )}

      {route.view === 'event' && (
        <EventPage
          eventId={route.eventId}
          onBack={() => setRoute({ view: 'room', roomId: route.roomId })}
          onDeleted={() => setRoute({ view: 'room', roomId: route.roomId })}
        />
      )}
    </main>
  );
}
