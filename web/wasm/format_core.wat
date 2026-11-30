;; EInkXT browser conversion policy core. All conversion and EPUB audit work is server-side.
(module
  (func (export "is_epub_input") (param $format i32) (result i32)
    local.get $format
    i32.const 1
    i32.eq
    local.get $format
    i32.const 2
    i32.eq
    i32.or
  )
  (func (export "supports_output") (param $format i32) (result i32)
    local.get $format
    i32.const 12
    i32.lt_u
  )
  (func (export "supports_input") (param $format i32) (result i32)
    local.get $format
    i32.const 15
    i32.lt_u
  )
  (func (export "needs_server_epub_tools") (param $format i32) (result i32)
    local.get $format
    i32.const 1
    i32.eq
    local.get $format
    i32.const 2
    i32.eq
    i32.or
  )
  (func (export "conversion_route") (param $input i32) (param $output i32) (result i32)
    local.get $input
    i32.const 15
    i32.lt_u
    local.get $output
    i32.const 12
    i32.lt_u
    i32.and
    if (result i32)
      i32.const 1
    else
      i32.const 0
    end
  )
)
