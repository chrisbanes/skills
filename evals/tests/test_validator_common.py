from evals.validators.compose_case import _has_test_call, _kotlin_code


def test_compose_ignores_calls_inside_nested_kotlin_comments():
    call = {"name": "animate", "arguments": {"value": "target"}}
    source = """
        @Test fun checksAnimation() {
            /* setup
                /* an inner comment */
                animate(value = target)
            */
        }
    """

    assert not _has_test_call(_kotlin_code(source), call)
    source += "\n@Test fun callsAnimation() { animate(value = target) }\n"
    assert _has_test_call(_kotlin_code(source), call)
