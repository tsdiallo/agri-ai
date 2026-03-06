import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:agri_ai/main.dart';
import 'package:agri_ai/theme/app_theme.dart';
import 'package:agri_ai/models/weather_model.dart';
import 'package:agri_ai/models/chat_message.dart';
import 'package:agri_ai/widgets/chat_bubble.dart';
import 'package:agri_ai/widgets/weather_card.dart';

void main() {
  group('AgriAI App Tests', () {
    testWidgets('App démarre sans erreur', (tester) async {
      await tester.pumpWidget(const ProviderScope(child: AgriAIApp()));
      await tester.pump();
      // 'AgriAI' est dans un ShaderMask Text, '🌾' dans un Container séparé
      expect(find.text('AgriAI'), findsOneWidget);
    });

    testWidgets('Navigation bottom bar affichée', (tester) async {
      await tester.pumpWidget(const ProviderScope(child: AgriAIApp()));
      await tester.pump();
      expect(find.text('Carte'), findsOneWidget);
      expect(find.text('AgriBot'), findsAtLeastNWidgets(1));
      expect(find.text('Cultures'), findsOneWidget);
    });

    testWidgets('Navigation tab Cultures fonctionne', (tester) async {
      await tester.pumpWidget(const ProviderScope(child: AgriAIApp()));
      await tester.pump();
      await tester.tap(find.text('Cultures'));
      await tester.pumpAndSettle();
      // Après tap, on devrait voir le sélecteur de ville
    });
  });

  group('WeatherModel Tests', () {
    test('WeatherModel.fromJson parse correctement', () {
      final json = {
        'city': 'Dakar',
        'temperature': 28.5,
        'humidity': 75.0,
        'precipitation': 0.0,
        'cloud_cover': 20.0,
        'weather_code': 0,
        'lat': 14.6925,
        'lon': -17.4467,
      };
      final model = WeatherModel.fromJson(json);
      expect(model.city, 'Dakar');
      expect(model.temperature, 28.5);
      expect(model.weatherEmoji, '☀️');
      expect(model.weatherDescription, 'Ciel dégagé');
      expect(model.weatherType, WeatherType.sunny);
    });

    test('WeatherModel code pluie', () {
      final json = {
        'city': 'Bamako',
        'temperature': 25.0,
        'humidity': 85.0,
        'precipitation': 5.0,
        'cloud_cover': 80.0,
        'weather_code': 61,
        'lat': 12.6,
        'lon': -8.0,
      };
      final model = WeatherModel.fromJson(json);
      expect(model.weatherType, WeatherType.rainy);
      expect(model.weatherEmoji, '🌧️');
    });

    test('WeatherModel code orage', () {
      final json = {
        'city': 'Niamey',
        'temperature': 32.0,
        'humidity': 60.0,
        'precipitation': 10.0,
        'cloud_cover': 95.0,
        'weather_code': 95,
        'lat': 13.5,
        'lon': 2.1,
      };
      final model = WeatherModel.fromJson(json);
      expect(model.weatherType, WeatherType.stormy);
    });
  });

  group('ChatMessage Tests', () {
    test('ChatMessage.fromUser crée message utilisateur', () {
      final msg = ChatMessage.fromUser('Quand semer le mil?');
      expect(msg.type, MessageType.user);
      expect(msg.text, 'Quand semer le mil?');
      expect(msg.isLoading, false);
    });

    test('ChatMessage.fromBot crée message bot', () {
      final msg = ChatMessage.fromBot('Le mil se sème en juin');
      expect(msg.type, MessageType.bot);
      expect(msg.isLoading, false);
    });

    test('ChatMessage.loading crée message chargement', () {
      final msg = ChatMessage.loading();
      expect(msg.isLoading, true);
      expect(msg.type, MessageType.bot);
    });

    test('ChatMessage.fromError crée message erreur', () {
      final msg = ChatMessage.fromError('Connexion impossible');
      expect(msg.type, MessageType.error);
    });
  });

  group('ChatBubble Widget Tests', () {
    testWidgets('Bulle utilisateur affichée à droite', (tester) async {
      final msg = ChatMessage.fromUser('Bonjour!');
      await tester.pumpWidget(
        MaterialApp(
          theme: AppTheme.dark,
          home: Scaffold(body: ChatBubble(message: msg)),
        ),
      );
      expect(find.text('Bonjour!'), findsOneWidget);
    });

    testWidgets('Bulle bot affichée avec avatar', (tester) async {
      final msg = ChatMessage.fromBot('Bonjour farmer!');
      await tester.pumpWidget(
        MaterialApp(
          theme: AppTheme.dark,
          home: Scaffold(body: ChatBubble(message: msg)),
        ),
      );
      expect(find.text('Bonjour farmer!'), findsOneWidget);
      expect(find.text('🌾'), findsOneWidget);
    });

    testWidgets('Bulle loading affiche animation', (tester) async {
      final msg = ChatMessage.loading();
      await tester.pumpWidget(
        MaterialApp(
          theme: AppTheme.dark,
          home: Scaffold(body: ChatBubble(message: msg)),
        ),
      );
      // La bulle de chargement affiche l'avatar 🌾 et les points animés, pas de texte
      expect(find.text('🌾'), findsOneWidget);
    });
  });

  group('WeatherCard Widget Tests', () {
    final testWeather = WeatherModel.fromJson({
      'city': 'Dakar',
      'temperature': 30.5,
      'humidity': 70.0,
      'precipitation': 0.0,
      'cloud_cover': 15.0,
      'weather_code': 0,
      'lat': 14.6925,
      'lon': -17.4467,
    });

    testWidgets('WeatherCard affiche les données', (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: AppTheme.dark,
          home: Scaffold(body: WeatherCard(weather: testWeather)),
        ),
      );
      expect(find.text('Dakar'), findsOneWidget);
      expect(find.textContaining('30'), findsWidgets);
    });

    testWidgets('WeatherCard compact affiche les données', (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: AppTheme.dark,
          home: Scaffold(body: WeatherCard(weather: testWeather, compact: true)),
        ),
      );
      expect(find.text('Dakar'), findsOneWidget);
    });
  });

  group('AppTheme Tests', () {
    test('Couleurs AgriAI correctes', () {
      // AppTheme.black = Color(0xFF090909), surface0 = Color(0xFF0F0F0F)
      expect(AppTheme.black, const Color(0xFF090909));
      expect(AppTheme.gold, const Color(0xFFD4AF37));
      expect(AppTheme.white, const Color(0xFFFFFFFF));
    });

    test('Thème sombre configuré', () {
      final theme = AppTheme.dark;
      expect(theme.brightness, Brightness.dark);
      // scaffoldBackgroundColor est surface0, pas black
      expect(theme.scaffoldBackgroundColor, AppTheme.surface0);
    });
  });
}
