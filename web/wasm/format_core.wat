;; EInkXT browser-local conversion policy. Conversion and EPUB tools execute in the browser.
(module
  (func $is_epub_input (export "is_epub_input") (param $format i32) (result i32)
    local.get $format i32.const 1 i32.eq
    local.get $format i32.const 2 i32.eq
    i32.or
  )
  (func (export "needs_local_epub_tools") (param $format i32) (result i32)
    local.get $format
    call $is_epub_input
  )
  (func $supports_output (export "supports_output") (param $format i32) (result i32)
    local.get $format i32.const 0 i32.eq
    local.get $format i32.const 1 i32.eq i32.or
    local.get $format i32.const 2 i32.eq i32.or
    local.get $format i32.const 3 i32.eq i32.or
    local.get $format i32.const 4 i32.eq i32.or
    local.get $format i32.const 5 i32.eq i32.or
    local.get $format i32.const 6 i32.eq i32.or
    local.get $format i32.const 7 i32.eq i32.or
    local.get $format i32.const 8 i32.eq i32.or
    local.get $format i32.const 9 i32.eq i32.or
    local.get $format i32.const 11 i32.eq i32.or
    local.get $format i32.const 12 i32.eq i32.or
    local.get $format i32.const 13 i32.eq i32.or
    local.get $format i32.const 14 i32.eq i32.or
    local.get $format i32.const 15 i32.eq i32.or
  )
  (func $supports_input (export "supports_input") (param $format i32) (result i32)
    local.get $format i32.const 0 i32.eq
    local.get $format i32.const 1 i32.eq i32.or
    local.get $format i32.const 2 i32.eq i32.or
    local.get $format i32.const 3 i32.eq i32.or
    local.get $format i32.const 4 i32.eq i32.or
    local.get $format i32.const 5 i32.eq i32.or
    local.get $format i32.const 6 i32.eq i32.or
    local.get $format i32.const 8 i32.eq i32.or
    local.get $format i32.const 9 i32.eq i32.or
    local.get $format i32.const 10 i32.eq i32.or
    local.get $format i32.const 11 i32.eq i32.or
    local.get $format i32.const 12 i32.eq i32.or
    local.get $format i32.const 13 i32.eq i32.or
    local.get $format i32.const 14 i32.eq i32.or
  )
  (func (export "conversion_route") (param $input i32) (param $output i32) (result i32)
    local.get $input
    call $supports_input
    local.get $output
    call $supports_output
    i32.and
  )
)
