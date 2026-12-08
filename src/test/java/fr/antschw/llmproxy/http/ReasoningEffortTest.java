package fr.antschw.llmproxy.http;

import static org.assertj.core.api.Assertions.assertThat;

import com.fasterxml.jackson.databind.JsonNode;
import fr.antschw.llmproxy.config.ConfigLoader;
import java.io.IOException;
import java.io.OutputStream;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Clock;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;

/** End-to-end handling of {@code reasoning_effort} for configured reasoning models. */
class ReasoningEffortTest {

  private static final String LOCAL_KEY = "local-secret";

  private final HttpClient client = HttpClient.newHttpClient();
  private FakeUpstream upstream;
  private ProxyServer proxy;

  @BeforeEach
  void start() throws IOException {
    upstream = new FakeUpstream("a");
    String config =
        """
        {
          "upstreams": [{"name": "a", "baseUrl": "%s", "apiKey": "key-a",
                         "passthroughModels": ["mistral-medium", "mistral-small"]}],
          "reasoningModels": {"mistral-medium*": ["none", "high"]},
          "localApiKeys": ["%s"],
          "listen": {"host": "127.0.0.1", "port": 0},
          "timeouts": {"request": "5s", "shutdown": "0s"}
        }
        """
            .formatted(upstream.baseUrl(), LOCAL_KEY);
    proxy =
        new ProxyServer(new ConfigLoader(name -> null).parse(config), Clock.systemUTC()).start();
  }

  @AfterEach
  void stop() {
    proxy.close();
    upstream.close();
    client.close();
  }

  @ParameterizedTest
  @CsvSource({
    "high, high",
    "none, none",
    "medium, high",
    "xhigh, high",
    "max, high",
    "minimal, none"
  })
  void forwardsTheClosestAcceptedEffort(String requested, String forwarded) throws Exception {
    HttpResponse<String> response = chat("mistral-medium", requested, false);

    assertThat(response.statusCode()).isEqualTo(200);
    JsonNode sent = Responses.JSON.readTree(upstream.received().getFirst().body());
    assertThat(sent.path("reasoning_effort").asText()).isEqualTo(forwarded);
    assertThat(sent.path("model").asText()).isEqualTo("mistral-medium");
  }

  @Test
  void dropsTheEffortOfModelsNotListed() throws Exception {
    HttpResponse<String> response = chat("mistral-small", "high", false);

    assertThat(response.statusCode()).isEqualTo(200);
    JsonNode sent = Responses.JSON.readTree(upstream.received().getFirst().body());
    assertThat(sent.has("reasoning_effort")).isFalse();
    assertThat(sent.path("model").asText()).isEqualTo("mistral-small");
  }

  @Test
  void streamsTheReasoningDeltasByteForByte() throws Exception {
    byte[] stream =
        ("data: {\"id\":\"c1\",\"choices\":[{\"index\":0,\"delta\":{\"role\":\"assistant\","
                + "\"reasoning\":\"Let me think\"}}]}\n\n"
                + "data: {\"id\":\"c1\",\"choices\":[{\"index\":0,\"delta\":{\"reasoning\":"
                + "\" about it: é, \\u00e9, \\n.\"}}]}\n\n"
                + "data: {\"id\":\"c1\",\"choices\":[{\"index\":0,\"delta\":{\"content\":\"Done\"}}]}"
                + "\n\n"
                + "data: {\"id\":\"c1\",\"choices\":[{\"index\":0,\"delta\":{},"
                + "\"finish_reason\":\"stop\"}],\"usage\":{\"prompt_tokens\":12,"
                + "\"completion_tokens\":7}}\n\n"
                + "data: [DONE]\n\n")
            .getBytes(StandardCharsets.UTF_8);
    upstream.behave((exchange, request) -> {
      exchange.getResponseHeaders().set("Content-Type", "text/event-stream");
      exchange.sendResponseHeaders(200, 0);
      try (OutputStream out = exchange.getResponseBody()) {
        // Several writes, so the proxy sees the stream in chunks.
        int third = stream.length / 3;
        out.write(stream, 0, third);
        out.flush();
        out.write(stream, third, third);
        out.flush();
        out.write(stream, 2 * third, stream.length - 2 * third);
      }
    });

    HttpResponse<byte[]> response =
        client.send(
            request(body("mistral-medium", "high", true)), HttpResponse.BodyHandlers.ofByteArray());

    assertThat(response.statusCode()).isEqualTo(200);
    assertThat(response.headers().firstValue("Content-Type")).hasValue("text/event-stream");
    assertThat(response.body()).isEqualTo(stream);
    assertThat(upstream.received().getFirst().body()).contains("\"reasoning_effort\":\"high\"");
  }

  private HttpResponse<String> chat(String model, String effort, boolean stream)
      throws IOException, InterruptedException {
    return client.send(request(body(model, effort, stream)), HttpResponse.BodyHandlers.ofString());
  }

  private HttpRequest request(String body) {
    return HttpRequest.newBuilder(
            URI.create("http://127.0.0.1:" + proxy.port() + "/v1/chat/completions"))
        .header("Authorization", "Bearer " + LOCAL_KEY)
        .header("Content-Type", "application/json")
        .POST(HttpRequest.BodyPublishers.ofString(body))
        .build();
  }

  private static String body(String model, String effort, boolean stream) {
    return """
    {"model":"%s","reasoning_effort":"%s","stream":%s,
     "messages":[{"role":"user","content":"hi"}]}
    """
        .formatted(model, effort, stream);
  }
}
