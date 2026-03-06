import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../models/chat_message.dart';
import '../services/api_service.dart';
import '../services/tts_service.dart';
import '../widgets/chat_bubble.dart';
import '../theme/app_theme.dart';
import 'home_screen.dart';
import 'map_screen.dart' show chatCityProvider;

final chatMessagesProvider =
    StateNotifierProvider<ChatNotifier, List<ChatMessage>>((ref) {
  return ChatNotifier();
});

final currentLocationProvider = StateProvider<Map<String, double>>(
  (_) => {'lat': 14.6925, 'lon': -17.4467},
);

class ChatNotifier extends StateNotifier<List<ChatMessage>> {
  ChatNotifier()
      : super([
          ChatMessage.fromBot(
            '🌾 Bonjour ! Je suis AgriBot, votre assistant agricole intelligent.\n\n'
            'Posez-moi n\'importe quelle question sur :\n'
            '• Quand et comment semer vos cultures\n'
            '• Les prévisions météo agricoles\n'
            '• Conseils d\'irrigation et fertilisation\n'
            '• Gestion des parasites et maladies',
          ),
        ]);

  void addMessage(ChatMessage msg) => state = [...state, msg];

  void replaceLoading(ChatMessage msg) {
    final msgs = [...state];
    final idx = msgs.lastIndexWhere((m) => m.isLoading);
    if (idx != -1) msgs[idx] = msg;
    state = msgs;
  }

  void clear() => state = [];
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
  void initState() {
    super.initState();
    // Pré-remplir depuis le bouton "Demander conseil" de MapScreen
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final city = ref.read(chatCityProvider);
      if (city != null && city.isNotEmpty) {
        _textCtrl.text = 'Conseils agricoles pour $city';
        ref.read(chatCityProvider.notifier).state = null;
      }
    });
  }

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

    final notifier  = ref.read(chatMessagesProvider.notifier);
    final lang      = ref.read(selectedLanguageProvider);
    final location  = ref.read(currentLocationProvider);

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
      final response =
          result['response'] as String? ?? 'Désolé, aucune réponse.';
      notifier.replaceLoading(
          ChatMessage.fromBot(response, weatherData: result['weather']));
    } catch (_) {
      notifier.replaceLoading(
        ChatMessage.fromError(
          'Serveur AgriAI non disponible.\n\nDémarre le backend :\ncd backend && python api.py',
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
        // ── Status bar ───────────────────────────────────────────────────
        _StatusBar(language: language),

        // ── Messages ─────────────────────────────────────────────────────
        Expanded(
          child: messages.isEmpty
              ? const _WelcomeState()
              : ListView.builder(
                  controller: _scrollCtrl,
                  padding: const EdgeInsets.fromLTRB(0, 12, 0, 16),
                  itemCount: messages.length,
                  itemBuilder: (_, i) => ChatBubble(message: messages[i]),
                ),
        ),

        // ── Suggestions rapides ───────────────────────────────────────────
        if (messages.length <= 1) _SuggestionRow(onTap: _sendMessage),

        // ── Barre de saisie ───────────────────────────────────────────────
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

// ── Status bar ────────────────────────────────────────────────────────────────
class _StatusBar extends ConsumerWidget {
  final String language;
  const _StatusBar({required this.language});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      decoration: BoxDecoration(
        color: AppTheme.surface0,
        border: Border(
          bottom: BorderSide(color: AppTheme.surface4, width: 1),
        ),
      ),
      child: Row(
        children: [
          // Indicateur online
          Container(
            width: 8,
            height: 8,
            decoration: const BoxDecoration(
              color: Color(0xFF4CAF50),
              shape: BoxShape.circle,
            ),
          ),
          const SizedBox(width: 8),
          const Text(
            'AgriBot',
            style: TextStyle(
              color: AppTheme.white,
              fontSize: 13,
              fontWeight: FontWeight.w600,
            ),
          ),
          const SizedBox(width: 6),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
            decoration: BoxDecoration(
              color: AppTheme.surface3,
              borderRadius: BorderRadius.circular(8),
            ),
            child: Text(
              language.toUpperCase(),
              style: const TextStyle(
                color: AppTheme.gold,
                fontSize: 9,
                fontWeight: FontWeight.w700,
                letterSpacing: 0.5,
              ),
            ),
          ),
          const Spacer(),
          // Clear button
          IconButton(
            icon: const Icon(Icons.delete_sweep_rounded, size: 18, color: Colors.grey),
            onPressed: () => ref.read(chatMessagesProvider.notifier).clear(),
            tooltip: 'Effacer l\'historique',
            visualDensity: VisualDensity.compact,
            padding: EdgeInsets.zero,
            constraints: const BoxConstraints(),
          ),
        ],
      ),
    );
  }
}

// ── Welcome state ─────────────────────────────────────────────────────────────
class _WelcomeState extends StatelessWidget {
  const _WelcomeState();

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            width: 80,
            height: 80,
            decoration: BoxDecoration(
              gradient: AppTheme.goldGradient,
              shape: BoxShape.circle,
              boxShadow: AppTheme.goldGlow,
            ),
            child: const Center(
              child: Text('🌾', style: TextStyle(fontSize: 36)),
            ),
          ),
          const SizedBox(height: 16),
          ShaderMask(
            shaderCallback: (b) => AppTheme.goldHorizontal.createShader(b),
            child: const Text(
              'AgriBot',
              style: TextStyle(
                color: Colors.white,
                fontSize: 28,
                fontWeight: FontWeight.w800,
                letterSpacing: 1,
              ),
            ),
          ),
          const SizedBox(height: 6),
          const Text(
            'Assistant Agricole Intelligent',
            style: TextStyle(color: Colors.grey, fontSize: 13),
          ),
        ],
      ),
    );
  }
}

// ── Suggestions rapides ───────────────────────────────────────────────────────
class _SuggestionRow extends StatelessWidget {
  final Function(String) onTap;
  const _SuggestionRow({required this.onTap});

  static const _suggestions = [
    ('🌾', 'Quand semer le mil ?'),
    ('🌦️', 'Météo cette semaine'),
    ('💧', 'Comment irriguer ?'),
    ('🌱', 'Cultures recommandées'),
  ];

  @override
  Widget build(BuildContext context) {
    return Container(
      height: 52,
      decoration: BoxDecoration(
        color: AppTheme.surface0,
        border: Border(
          top: BorderSide(color: AppTheme.surface4, width: 1),
        ),
      ),
      child: ListView.separated(
        scrollDirection: Axis.horizontal,
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        itemCount: _suggestions.length,
        separatorBuilder: (_, __) => const SizedBox(width: 8),
        itemBuilder: (_, i) {
          final (emoji, text) = _suggestions[i];
          return GestureDetector(
            onTap: () => onTap(text),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
              decoration: BoxDecoration(
                color: AppTheme.surface3,
                borderRadius: BorderRadius.circular(20),
                border: Border.all(color: AppTheme.gold.withValues(alpha:0.3)),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(emoji, style: const TextStyle(fontSize: 13)),
                  const SizedBox(width: 6),
                  Text(
                    text,
                    style: const TextStyle(
                      color: AppTheme.white,
                      fontSize: 12,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                ],
              ),
            ),
          );
        },
      ),
    );
  }
}

// ── Input bar ─────────────────────────────────────────────────────────────────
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
    final bottom = MediaQuery.of(context).padding.bottom;

    return Container(
      padding: EdgeInsets.fromLTRB(12, 10, 12, bottom + 80),
      decoration: BoxDecoration(
        color: AppTheme.surface1,
        border: Border(
          top: BorderSide(color: AppTheme.surface4, width: 1),
        ),
      ),
      child: Row(
        children: [
          // TTS button
          _IconBtn(
            icon: Icons.volume_up_rounded,
            onPressed: onTts,
            tooltip: 'Lire la réponse',
          ),
          const SizedBox(width: 8),
          // Text field
          Expanded(
            child: Container(
              decoration: BoxDecoration(
                color: AppTheme.surface3,
                borderRadius: BorderRadius.circular(28),
                border: Border.all(color: AppTheme.gold.withValues(alpha:0.2)),
              ),
              child: TextField(
                controller: controller,
                style: const TextStyle(color: AppTheme.white, fontSize: 14),
                maxLines: 4,
                minLines: 1,
                textInputAction: TextInputAction.send,
                onSubmitted: (_) => onSend(),
                decoration: const InputDecoration(
                  hintText: 'Posez votre question…',
                  hintStyle: TextStyle(color: Colors.grey, fontSize: 14),
                  border: InputBorder.none,
                  enabledBorder: InputBorder.none,
                  focusedBorder: InputBorder.none,
                  contentPadding:
                      EdgeInsets.symmetric(horizontal: 18, vertical: 12),
                ),
              ),
            ),
          ),
          const SizedBox(width: 8),
          // Send button
          isSending
              ? const SizedBox(
                  width: 44,
                  height: 44,
                  child: Padding(
                    padding: EdgeInsets.all(10),
                    child: CircularProgressIndicator(
                      color: AppTheme.gold,
                      strokeWidth: 2.5,
                    ),
                  ),
                )
              : _SendBtn(onPressed: onSend),
        ],
      ),
    );
  }
}

class _IconBtn extends StatelessWidget {
  final IconData icon;
  final VoidCallback onPressed;
  final String tooltip;

  const _IconBtn({
    required this.icon,
    required this.onPressed,
    required this.tooltip,
  });

  @override
  Widget build(BuildContext context) {
    return Tooltip(
      message: tooltip,
      child: InkWell(
        onTap: onPressed,
        borderRadius: BorderRadius.circular(22),
        child: Container(
          width: 44,
          height: 44,
          decoration: BoxDecoration(
            color: AppTheme.surface3,
            shape: BoxShape.circle,
            border: Border.all(color: AppTheme.gold.withValues(alpha:0.2)),
          ),
          child: Icon(icon, color: AppTheme.gold, size: 20),
        ),
      ),
    );
  }
}

class _SendBtn extends StatelessWidget {
  final VoidCallback onPressed;
  const _SendBtn({required this.onPressed});

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onPressed,
      child: Container(
        width: 44,
        height: 44,
        decoration: BoxDecoration(
          gradient: AppTheme.goldGradient,
          shape: BoxShape.circle,
          boxShadow: [
            BoxShadow(
              color: AppTheme.gold.withValues(alpha:0.4),
              blurRadius: 10,
              offset: const Offset(0, 2),
            ),
          ],
        ),
        child: const Icon(Icons.send_rounded, color: AppTheme.black, size: 18),
      ),
    );
  }
}
