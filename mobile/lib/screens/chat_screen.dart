import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../models/chat_message.dart';
import '../services/api_service.dart';
import '../services/tts_service.dart';
import '../widgets/chat_bubble.dart';
import '../theme/app_theme.dart';
import 'home_screen.dart';

final chatMessagesProvider =
    StateNotifierProvider<ChatNotifier, List<ChatMessage>>((ref) {
  return ChatNotifier();
});

final currentLocationProvider = StateProvider<Map<String, double>>(
  (_) => {'lat': 14.6925, 'lon': -17.4467}, // Dakar par défaut
);

class ChatNotifier extends StateNotifier<List<ChatMessage>> {
  ChatNotifier() : super([]) {
    // Message de bienvenue
    state = [
      ChatMessage.fromBot(
        '🌾 Bonjour ! Je suis AgriBot, votre assistant agricole.\n\n'
        'Je peux vous aider avec :\n'
        '• Quand semer vos cultures\n'
        '• Les prévisions météo\n'
        '• Les conseils d\'irrigation\n'
        '• La gestion des parasites\n\n'
        'Posez-moi une question !',
      ),
    ];
  }

  void addMessage(ChatMessage msg) {
    state = [...state, msg];
  }

  void replaceLoading(ChatMessage msg) {
    final msgs = [...state];
    final idx = msgs.lastIndexWhere((m) => m.isLoading);
    if (idx != -1) msgs[idx] = msg;
    state = msgs;
  }

  void clear() {
    state = [];
  }
}

class ChatScreen extends ConsumerStatefulWidget {
  const ChatScreen({super.key});

  @override
  ConsumerState<ChatScreen> createState() => _ChatScreenState();
}

class _ChatScreenState extends ConsumerState<ChatScreen> {
  final TextEditingController _textCtrl = TextEditingController();
  final ScrollController _scrollCtrl = ScrollController();
  final TtsService _tts = TtsService();
  final ApiService _api = ApiService();
  bool _isSending = false;

  @override
  void dispose() {
    _textCtrl.dispose();
    _scrollCtrl.dispose();
    _tts.dispose();
    super.dispose();
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollCtrl.hasClients) {
        _scrollCtrl.animateTo(
          _scrollCtrl.position.maxScrollExtent,
          duration: const Duration(milliseconds: 300),
          curve: Curves.easeOut,
        );
      }
    });
  }

  Future<void> _sendMessage(String text) async {
    if (text.trim().isEmpty || _isSending) return;

    final notifier = ref.read(chatMessagesProvider.notifier);
    final lang = ref.read(selectedLanguageProvider);
    final location = ref.read(currentLocationProvider);

    _textCtrl.clear();
    setState(() => _isSending = true);

    notifier.addMessage(ChatMessage.fromUser(text));
    notifier.addMessage(ChatMessage.loading());
    _scrollToBottom();

    try {
      final result = await _api.chat(
        message: text,
        lat: location['lat']!,
        lon: location['lon']!,
        language: lang,
      );
      final response = result['response'] as String? ?? 'Désolé, pas de réponse.';
      notifier.replaceLoading(ChatMessage.fromBot(response, weatherData: result['weather']));
    } catch (e) {
      notifier.replaceLoading(
        ChatMessage.fromError(
          'Erreur de connexion. Vérifiez que le serveur AgriAI est démarré.\n\n'
          'Commande: cd backend && python api.py',
        ),
      );
    } finally {
      setState(() => _isSending = false);
      _scrollToBottom();
    }
  }

  @override
  Widget build(BuildContext context) {
    final messages = ref.watch(chatMessagesProvider);
    final language = ref.watch(selectedLanguageProvider);

    return Column(
      children: [
        // Barre de langue + statut serveur
        _TopBar(language: language),

        // Messages
        Expanded(
          child: messages.isEmpty
              ? const _EmptyChat()
              : ListView.builder(
                  controller: _scrollCtrl,
                  padding: const EdgeInsets.only(top: 8, bottom: 8),
                  itemCount: messages.length,
                  itemBuilder: (_, i) => ChatBubble(message: messages[i]),
                ),
        ),

        // Boutons de suggestion rapide
        if (messages.length <= 1) _SuggestionChips(onTap: _sendMessage),

        // Zone de saisie
        _InputBar(
          controller: _textCtrl,
          isSending: _isSending,
          onSend: () => _sendMessage(_textCtrl.text),
          onTts: () async {
            final last = messages.lastWhere(
              (m) => m.type == MessageType.bot && !m.isLoading,
              orElse: () => ChatMessage.fromBot(''),
            );
            if (last.text.isNotEmpty) {
              await _tts.speak(last.text, language: language);
            }
          },
        ),
      ],
    );
  }
}

class _TopBar extends ConsumerWidget {
  final String language;
  const _TopBar({required this.language});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      color: AppTheme.darkGray,
      child: Row(
        children: [
          const Icon(Icons.circle, color: Colors.green, size: 10),
          const SizedBox(width: 6),
          Text(
            'AgriBot — ${language == 'fr' ? 'Français' : language == 'wo' ? 'Wolof' : 'English'}',
            style: const TextStyle(color: Colors.grey, fontSize: 12),
          ),
          const Spacer(),
          IconButton(
            icon: const Icon(Icons.delete_outline, size: 18, color: Colors.grey),
            onPressed: () => ref.read(chatMessagesProvider.notifier).clear(),
            tooltip: 'Effacer',
            padding: EdgeInsets.zero,
            constraints: const BoxConstraints(),
          ),
        ],
      ),
    );
  }
}

class _SuggestionChips extends StatelessWidget {
  final Function(String) onTap;
  const _SuggestionChips({required this.onTap});

  static const _suggestions = [
    'Quand semer le mil ?',
    'Météo cette semaine',
    'Comment irriguer ?',
    'Cultures recommandées',
  ];

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      height: 44,
      child: ListView.separated(
        scrollDirection: Axis.horizontal,
        padding: const EdgeInsets.symmetric(horizontal: 12),
        itemCount: _suggestions.length,
        separatorBuilder: (_, __) => const SizedBox(width: 8),
        itemBuilder: (_, i) => ActionChip(
          label: Text(
            _suggestions[i],
            style: const TextStyle(color: AppTheme.gold, fontSize: 12),
          ),
          backgroundColor: AppTheme.darkGray,
          side: const BorderSide(color: AppTheme.gold, width: 0.8),
          onPressed: () => onTap(_suggestions[i]),
        ),
      ),
    );
  }
}

class _InputBar extends StatelessWidget {
  final TextEditingController controller;
  final bool isSending;
  final VoidCallback onSend;
  final VoidCallback onTts;

  const _InputBar({
    required this.controller,
    required this.isSending,
    required this.onSend,
    required this.onTts,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.fromLTRB(12, 8, 12, 16),
      color: AppTheme.darkGray,
      child: Row(
        children: [
          // Bouton voix (TTS)
          IconButton(
            icon: const Icon(Icons.volume_up, color: AppTheme.gold),
            onPressed: onTts,
            tooltip: 'Lire la réponse',
          ),
          // Champ de texte
          Expanded(
            child: TextField(
              controller: controller,
              style: const TextStyle(color: AppTheme.white),
              maxLines: 3,
              minLines: 1,
              textInputAction: TextInputAction.send,
              onSubmitted: (_) => onSend(),
              decoration: const InputDecoration(
                hintText: 'Posez votre question...',
              ),
            ),
          ),
          const SizedBox(width: 8),
          // Bouton envoyer
          isSending
              ? const SizedBox(
                  width: 40,
                  height: 40,
                  child: CircularProgressIndicator(
                    color: AppTheme.gold,
                    strokeWidth: 2,
                  ),
                )
              : IconButton(
                  icon: const Icon(Icons.send, color: AppTheme.gold),
                  onPressed: onSend,
                  tooltip: 'Envoyer',
                ),
        ],
      ),
    );
  }
}

class _EmptyChat extends StatelessWidget {
  const _EmptyChat();

  @override
  Widget build(BuildContext context) {
    return const Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text('🌾', style: TextStyle(fontSize: 48)),
          SizedBox(height: 12),
          Text(
            'AgriBot',
            style: TextStyle(
              color: AppTheme.gold,
              fontSize: 24,
              fontWeight: FontWeight.bold,
            ),
          ),
          SizedBox(height: 8),
          Text(
            'Assistant Agricole',
            style: TextStyle(color: Colors.grey),
          ),
        ],
      ),
    );
  }
}
