package fr.antschw.llmproxy.http;

import static org.assertj.core.api.Assertions.assertThat;

import com.fasterxml.jackson.databind.node.ObjectNode;
import java.io.IOException;
import java.util.Map;
import org.junit.jupiter.api.Test;

class RequestNormalizerTest {

  @Test
  void renamesMaxCompletionTokens() throws IOException {
    ObjectNode request = parse("{\"model\":\"m\",\"max_completion_tokens\":512}");

    assertThat(RequestNormalizer.normalizeChatCompletions(request))
        .containsExactly("renamed max_completion_tokens to max_tokens");

    assertThat(request.has("max_completion_tokens")).isFalse();
    assertThat(request.path("max_tokens").asInt()).isEqualTo(512);
  }

  @Test
  void keepsAnExistingMaxTokens() throws IOException {
    ObjectNode request = parse("{\"max_tokens\":100,\"max_completion_tokens\":512}");

    RequestNormalizer.normalizeChatCompletions(request);

    assertThat(request.has("max_completion_tokens")).isFalse();
    assertThat(request.path("max_tokens").asInt()).isEqualTo(100);
  }

  @Test
  void removesUnsupportedFields() throws IOException {
    ObjectNode request =
        parse(
            """
            {"model":"m","stream":true,"stream_options":{"include_usage":true},"store":false,
             "reasoning_effort":"high","parallel_tool_calls":true,"temperature":0.2}
            """);

    assertThat(RequestNormalizer.normalizeChatCompletions(request)).hasSize(4);

    assertThat(request.properties())
        .extracting(Map.Entry::getKey)
        .containsExactly("model", "stream", "temperature");
  }

  @Test
  void removesStrictFromToolFunctions() throws IOException {
    ObjectNode request =
        parse(
            """
            {"tools":[
              {"type":"function","function":{"name":"read","parameters":{},"strict":false}},
              {"type":"function","function":{"name":"write","parameters":{}}}
            ]}
            """);

    assertThat(RequestNormalizer.normalizeChatCompletions(request))
        .containsExactly("removed strict from 1 tool(s)");

    assertThat(request.path("tools").get(0).path("function").has("strict")).isFalse();
    assertThat(request.path("tools").get(0).path("function").path("name").asText())
        .isEqualTo("read");
  }

  @Test
  void turnsDeveloperMessagesIntoSystemMessages() throws IOException {
    ObjectNode request =
        parse(
            """
            {"messages":[{"role":"developer","content":"rules"},{"role":"user","content":"hi"}]}
            """);

    assertThat(RequestNormalizer.normalizeChatCompletions(request))
        .containsExactly("turned 1 developer message(s) into system");

    assertThat(request.path("messages").findValuesAsText("role")).containsExactly("system", "user");
  }

  @Test
  void leavesACompatibleRequestUntouched() throws IOException {
    String body =
        """
        {"model":"m","max_tokens":10,"stream":true,"messages":[{"role":"system","content":"s"}],
         "tools":[{"type":"function","function":{"name":"read","parameters":{}}}]}
        """;
    ObjectNode request = parse(body);

    assertThat(RequestNormalizer.normalizeChatCompletions(request)).isEmpty();
    assertThat(request).isEqualTo(parse(body));
  }

  private static ObjectNode parse(String json) throws IOException {
    return (ObjectNode) Responses.JSON.readTree(json);
  }
}
