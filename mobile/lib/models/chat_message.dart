enum MessageType { user, bot, error }

class ChatMessage {
  final String text;
  final MessageType type;
  final DateTime timestamp;
  final Map<String, dynamic>? weatherData;
  final bool isLoading;

  const ChatMessage({
    required this.text,
    required this.type,
    required this.timestamp,
    this.weatherData,
    this.isLoading = false,
  });

  static ChatMessage loading() => ChatMessage(
        text: '',
        type: MessageType.bot,
        timestamp: DateTime.now(),
        isLoading: true,
      );

  static ChatMessage fromUser(String text) => ChatMessage(
        text: text,
        type: MessageType.user,
        timestamp: DateTime.now(),
      );

  static ChatMessage fromBot(String text, {Map<String, dynamic>? weatherData}) =>
      ChatMessage(
        text: text,
        type: MessageType.bot,
        timestamp: DateTime.now(),
        weatherData: weatherData,
      );

  static ChatMessage fromError(String text) => ChatMessage(
        text: text,
        type: MessageType.error,
        timestamp: DateTime.now(),
      );
}
