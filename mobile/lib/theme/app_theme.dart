import 'package:flutter/material.dart';

class AppTheme {
  // ── Palette officielle AgriAI ──────────────────────────────────────────────
  static const Color black      = Color(0xFF090909);
  static const Color white      = Color(0xFFFFFFFF);
  static const Color gold       = Color(0xFFD4AF37);
  static const Color goldLight  = Color(0xFFE8CC5A);
  static const Color goldDark   = Color(0xFFAA8C1C);

  // Surfaces
  static const Color surface0   = Color(0xFF0F0F0F); // fond global
  static const Color surface1   = Color(0xFF161616); // cartes niveau 1
  static const Color surface2   = Color(0xFF1E1E1E); // cartes niveau 2
  static const Color surface3   = Color(0xFF262626); // inputs, chips
  static const Color surface4   = Color(0xFF303030); // dividers

  // Aliases (compatibilité backward)
  static const Color darkGray   = surface1;
  static const Color mediumGray = surface2;
  static const Color lightGray  = surface3;

  // ── Gradients ─────────────────────────────────────────────────────────────
  static const LinearGradient goldGradient = LinearGradient(
    colors: [goldLight, gold, goldDark],
    stops: [0.0, 0.5, 1.0],
  );

  static const LinearGradient goldHorizontal = LinearGradient(
    begin: Alignment.centerLeft,
    end: Alignment.centerRight,
    colors: [goldLight, goldDark],
  );

  static const LinearGradient bgGradient = LinearGradient(
    begin: Alignment.topCenter,
    end: Alignment.bottomCenter,
    colors: [Color(0xFF0F0F0F), Color(0xFF060606)],
  );

  static const LinearGradient cardGradient = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [surface2, surface1],
  );

  // ── BoxShadows ────────────────────────────────────────────────────────────
  static List<BoxShadow> get goldGlow => [
    BoxShadow(color: gold.withValues(alpha:0.25), blurRadius: 18, spreadRadius: 1),
    BoxShadow(color: gold.withValues(alpha:0.10), blurRadius: 40, spreadRadius: 4),
  ];

  static List<BoxShadow> get softShadow => [
    BoxShadow(color: Colors.black.withValues(alpha:0.6), blurRadius: 12, offset: const Offset(0, 4)),
  ];

  // ── Decorations ────────────────────────────────────────────────────────────
  static BoxDecoration glassCard({double radius = 16, double borderOpacity = 0.18}) =>
      BoxDecoration(
        color: surface1.withValues(alpha:0.92),
        borderRadius: BorderRadius.circular(radius),
        border: Border.all(color: gold.withValues(alpha:borderOpacity), width: 1),
        boxShadow: softShadow,
      );

  static BoxDecoration goldBorderCard({double radius = 16}) => BoxDecoration(
    gradient: cardGradient,
    borderRadius: BorderRadius.circular(radius),
    border: Border.all(color: gold.withValues(alpha:0.22), width: 1),
    boxShadow: softShadow,
  );

  // ── Material Theme ─────────────────────────────────────────────────────────
  static ThemeData get dark => ThemeData(
        useMaterial3: true,
        brightness: Brightness.dark,
        scaffoldBackgroundColor: surface0,
        primaryColor: gold,
        colorScheme: const ColorScheme.dark(
          primary: gold,
          secondary: goldLight,
          surface: surface1,
          onPrimary: black,
          onSecondary: black,
          onSurface: white,
        ),
        appBarTheme: const AppBarTheme(
          backgroundColor: surface0,
          foregroundColor: white,
          elevation: 0,
          scrolledUnderElevation: 0,
          centerTitle: true,
          titleTextStyle: TextStyle(
            color: gold,
            fontSize: 20,
            fontWeight: FontWeight.w700,
            letterSpacing: 1.4,
          ),
        ),
        bottomNavigationBarTheme: const BottomNavigationBarThemeData(
          backgroundColor: Colors.transparent,
          selectedItemColor: gold,
          unselectedItemColor: Colors.grey,
          elevation: 0,
          type: BottomNavigationBarType.fixed,
        ),
        cardTheme: CardThemeData(
          color: surface1,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(16),
            side: BorderSide(color: gold.withValues(alpha:0.12)),
          ),
          elevation: 0,
          margin: EdgeInsets.zero,
        ),
        inputDecorationTheme: InputDecorationTheme(
          filled: true,
          fillColor: surface3,
          border: OutlineInputBorder(
            borderRadius: BorderRadius.circular(28),
            borderSide: BorderSide.none,
          ),
          enabledBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(28),
            borderSide: BorderSide(color: gold.withValues(alpha:0.15), width: 1),
          ),
          focusedBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(28),
            borderSide: const BorderSide(color: gold, width: 1.5),
          ),
          hintStyle: const TextStyle(color: Colors.grey, fontSize: 14),
          contentPadding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
        ),
        elevatedButtonTheme: ElevatedButtonThemeData(
          style: ElevatedButton.styleFrom(
            backgroundColor: gold,
            foregroundColor: black,
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(28)),
            padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 14),
            elevation: 0,
            textStyle: const TextStyle(fontWeight: FontWeight.w700, fontSize: 14),
          ),
        ),
        textButtonTheme: TextButtonThemeData(
          style: TextButton.styleFrom(foregroundColor: gold),
        ),
        chipTheme: ChipThemeData(
          backgroundColor: surface3,
          selectedColor: gold.withValues(alpha:0.2),
          side: BorderSide(color: gold.withValues(alpha:0.35)),
          labelStyle: const TextStyle(color: white, fontSize: 12),
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
        ),
        dividerTheme: DividerThemeData(color: surface4, thickness: 1),
        iconTheme: const IconThemeData(color: gold, size: 22),
        textTheme: const TextTheme(
          displayLarge: TextStyle(color: white, fontWeight: FontWeight.w800, letterSpacing: -1),
          headlineLarge: TextStyle(color: white, fontWeight: FontWeight.w700),
          headlineMedium: TextStyle(color: white, fontWeight: FontWeight.w600),
          titleLarge: TextStyle(color: white, fontWeight: FontWeight.w600),
          titleMedium: TextStyle(color: white, fontWeight: FontWeight.w500),
          bodyLarge: TextStyle(color: white, height: 1.5),
          bodyMedium: TextStyle(color: Colors.grey, height: 1.4),
          labelLarge: TextStyle(color: gold, fontWeight: FontWeight.w700),
          labelMedium: TextStyle(color: gold, fontWeight: FontWeight.w600, letterSpacing: 0.4),
        ),
      );
}
