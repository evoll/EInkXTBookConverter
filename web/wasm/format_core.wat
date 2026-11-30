;; EInkXT browser capability core. ABI: integer format IDs are documented in README.md.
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
)
