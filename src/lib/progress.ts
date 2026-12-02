import { Alert, Platform } from 'react-native';

export const LESSON_XP = 100;

type AddXp = (amount: number, source?: string) => Promise<{ awarded: boolean }>;

function notify(title: string, message: string) {
  // Alert.alert does nothing on web
  if (Platform.OS === 'web') {
    if (typeof window !== 'undefined') window.alert(`${title}\n\n${message}`);
    return;
  }
  Alert.alert(title, message);
}

/**
 * Sends the lesson's XP to the API (saved in the database) and updates the global
 * profile state, so the counters on Home and Profile change immediately.
 * `lessonId` makes each lesson pay XP only once, even if it is replayed.
 * Failures never block the lesson's local unlock.
 */
export async function awardLessonXp(
  addXp: AddXp,
  lessonId: string,
  amount: number = LESSON_XP
): Promise<boolean> {
  try {
    const { awarded } = await addXp(amount, lessonId);
    if (!awarded) {
      notify('Lição já concluída', 'O XP desta lição já foi contabilizado. Siga para a próxima aventura!');
    }
    return awarded;
  } catch (error) {
    const message = error instanceof Error ? error.message : 'Erro desconhecido.';
    notify('Não foi possível sincronizar seu XP', message);
    return false;
  }
}
