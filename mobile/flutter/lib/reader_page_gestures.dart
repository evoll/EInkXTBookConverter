import 'dart:async';

// ignore: deprecated_member_use
import 'package:flutter/material.dart';

/// Observe gestures without stealing scrolling, long-press selection or pinch
/// zoom from the reader's child. One contact must start and finish a turn.
class ReaderPageGestures extends StatefulWidget {
  const ReaderPageGestures({
    super.key,
    required this.child,
    required this.onPrevious,
    required this.onNext,
    required this.onCenter,
    this.canTurn,
  });

  final Widget child;
  final VoidCallback onPrevious, onNext, onCenter;
  final bool Function()? canTurn;

  @override
  State<ReaderPageGestures> createState() => _ReaderPageGesturesState();
}

class _ReaderPageGesturesState extends State<ReaderPageGestures> {
  final Set<int> _contacts = {};
  Offset? _start;
  Duration? _time;
  double _maxDistance = 0;
  bool _eligible = false;
  bool _tapExpired = false;
  Timer? _tapTimer;

  void _down(PointerDownEvent event) {
    _contacts.add(event.pointer);
    if (_contacts.length != 1) {
      _eligible = false;
      return;
    }
    _start = event.localPosition;
    _time = event.timeStamp;
    _maxDistance = 0;
    _tapExpired = false;
    _tapTimer?.cancel();
    _tapTimer = Timer(const Duration(milliseconds: 280), () {
      _tapExpired = true;
      // A stationary long press belongs to text selection, not page turns.
      if (_maxDistance <= 12) _eligible = false;
    });
    _eligible = widget.canTurn?.call() ?? true;
  }

  void _move(PointerMoveEvent event) {
    if (_start == null || !_eligible) return;
    final distance = (event.localPosition - _start!).distance;
    if (distance > _maxDistance) _maxDistance = distance;
  }

  void _up(PointerUpEvent event) {
    _contacts.remove(event.pointer);
    _tapTimer?.cancel();
    final start = _start;
    if (!_eligible || _contacts.isNotEmpty || start == null) return;
    _eligible = false;
    if (!(widget.canTurn?.call() ?? true)) return;
    final delta = event.localPosition - start;
    final elapsed = event.timeStamp - _time!;
    if (elapsed < const Duration(milliseconds: 900) &&
        delta.dx.abs() >= 48 &&
        delta.dx.abs() > delta.dy.abs() * 1.5) {
      (delta.dx < 0 ? widget.onNext : widget.onPrevious)();
      return;
    }
    if (_tapExpired ||
        elapsed > const Duration(milliseconds: 280) ||
        _maxDistance > 12 ||
        delta.distance > 12) {
      return;
    }
    final width = context.size?.width ?? 0;
    if (width <= 0) return;
    final fraction = start.dx / width;
    if (fraction < .30) {
      widget.onPrevious();
    } else if (fraction > .70) {
      widget.onNext();
    } else {
      widget.onCenter();
    }
  }

  @override
  void dispose() {
    _tapTimer?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Listener(
    behavior: HitTestBehavior.opaque,
    onPointerDown: _down,
    onPointerMove: _move,
    onPointerUp: _up,
    onPointerCancel: (event) {
      _contacts.remove(event.pointer);
      _tapTimer?.cancel();
      _eligible = false;
    },
    child: widget.child,
  );
}
