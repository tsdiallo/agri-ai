import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:agri_ai/main.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  group('Tests d\'intégration AgriAI', () {
    testWidgets('Navigation complète entre les onglets', (tester) async {
      await tester.pumpWidget(const ProviderScope(child: AgriAIApp()));
      await tester.pumpAndSettle();

      // Vérifier l'écran principal
      expect(find.text('🌾 AgriAI'), findsOneWidget);

      // Naviguer vers Chat
      await tester.tap(find.text('AgriBot'));
      await tester.pumpAndSettle();
      expect(find.text('AgriBot'), findsWidgets);

      // Naviguer vers Cultures
      await tester.tap(find.text('Cultures'));
      await tester.pumpAndSettle();

      // Naviguer vers Carte
      await tester.tap(find.text('Carte'));
      await tester.pumpAndSettle();
    });

    testWidgets('Sélecteur de langue fonctionne', (tester) async {
      await tester.pumpWidget(const ProviderScope(child: AgriAIApp()));
      await tester.pumpAndSettle();

      // Chercher l'icône de langue
      await tester.tap(find.text('🇫🇷'));
      await tester.pumpAndSettle();

      // Le menu de langue devrait apparaître
      expect(find.text('🇸🇳  Wolof'), findsOneWidget);

      // Sélectionner Wolof
      await tester.tap(find.text('🇸🇳  Wolof'));
      await tester.pumpAndSettle();
    });

    testWidgets('Chat - message de bienvenue visible', (tester) async {
      await tester.pumpWidget(const ProviderScope(child: AgriAIApp()));
      await tester.pumpAndSettle();

      await tester.tap(find.text('AgriBot'));
      await tester.pumpAndSettle();

      expect(find.textContaining('AgriBot'), findsWidgets);
    });
  });
}
