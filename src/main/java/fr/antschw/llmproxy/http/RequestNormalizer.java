package fr.antschw.llmproxy.http;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import fr.antschw.llmproxy.routing.ReasoningModels;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

/**
 * Rewrites chat completion requests so that upstreams with a strict Mistral-like schema accept
 * them.
 *
 * <p>Some upstreams sit behind a gateway validating every request body against the Mistral API
 * schema, and reject any unknown field with a {@code 400} ({@code OASValidation}). OpenAI clients
 * (e.g. the AI SDK used by opencode) send fields that schema does not know, without a setting to
 * turn them off. The proxy therefore:
 *
 * <ul>
 *   <li>renames {@code max_completion_tokens} to {@code max_tokens} (an existing {@code max_tokens}
 *       wins);
 *   <li>removes {@code stream_options}, {@code store} and {@code parallel_tool_calls};
 *   <li>removes {@code reasoning_effort}, except for the configured {@link ReasoningModels}: there
 *       it is kept, or replaced by the closest effort the model accepts;
 *   <li>removes {@code strict} from every {@code tools[].function};
 *   <li>turns the {@code developer} message role into {@code system};
 *   <li>removes the reasoning some clients (e.g. pi) echo back in history messages ({@code
 *       reasoning}, {@code reasoning_content}, {@code reasoning_details}, {@code reasoning_text},
 *       {@code thinking}); every other message field is kept.
 * </ul>
 *
 * Without {@code stream_options.include_usage}, Mistral still sends the token usage in the last
 * chunk of a stream, so usage tracking and silent truncation detection keep working.
 */
final class RequestNormalizer {

  /** API path of the requests this class rewrites, relative to the API base. */
  static final String CHAT_COMPLETIONS = "/chat/completions";

  private static final List<String> UNSUPPORTED_FIELDS =
      List.of("stream_options", "store", "parallel_tool_calls");

  private static final String REASONING_EFFORT = "reasoning_effort";

  /** Reasoning echoed back in history messages by some clients; strict schemas reject it. */
  private static final List<String> MESSAGE_REASONING_FIELDS =
      List.of("reasoning", "reasoning_content", "reasoning_details", "reasoning_text", "thinking");

  private RequestNormalizer() {}

  /**
   * Rewrites a chat completion request in place.
   *
   * @param request the request body
   * @return the changes made, described for the logs; empty when the request was left untouched
   */
  static List<String> normalizeChatCompletions(ObjectNode request) {
    return normalizeChatCompletions(request, ReasoningModels.NONE);
  }

  /**
   * Rewrites a chat completion request in place.
   *
   * @param request the request body
   * @param reasoning models whose {@code reasoning_effort} is forwarded
   * @return the changes made, described for the logs; empty when the request was left untouched
   */
  static List<String> normalizeChatCompletions(ObjectNode request, ReasoningModels reasoning) {
    List<String> changes = new ArrayList<>();

    String model = request.path("model").isTextual() ? request.get("model").asText() : null;
    Optional<List<String>> efforts = reasoning.effortsFor(model);
    JsonNode effort = request.get(REASONING_EFFORT);
    if (effort != null) {
      Optional<String> forwarded =
          efforts.flatMap(accepted -> ReasoningModels.closest(effort.asText(), accepted));
      if (forwarded.isEmpty()) {
        request.remove(REASONING_EFFORT);
        changes.add("removed " + REASONING_EFFORT);
      } else if (!forwarded.get().equals(effort.asText())) {
        request.put(REASONING_EFFORT, forwarded.get());
        changes.add(
            "replaced " + REASONING_EFFORT + " " + effort.asText() + " with " + forwarded.get());
      }
    }

    JsonNode maxCompletionTokens = request.remove("max_completion_tokens");
    if (maxCompletionTokens != null) {
      if (request.has("max_tokens")) {
        changes.add("removed max_completion_tokens (max_tokens already set)");
      } else {
        request.set("max_tokens", maxCompletionTokens);
        changes.add("renamed max_completion_tokens to max_tokens");
      }
    }

    for (String field : UNSUPPORTED_FIELDS) {
      if (request.remove(field) != null) {
        changes.add("removed " + field);
      }
    }

    int strictRemoved = 0;
    for (JsonNode tool : request.path("tools")) {
      if (tool.get("function") instanceof ObjectNode function
          && function.remove("strict") != null) {
        strictRemoved++;
      }
    }
    if (strictRemoved > 0) {
      changes.add("removed strict from " + strictRemoved + " tool(s)");
    }

    int developerMessages = 0;
    int reasoningRemoved = 0;
    for (JsonNode message : request.path("messages")) {
      if (!(message instanceof ObjectNode object)) {
        continue;
      }
      if ("developer".equals(object.path("role").asText())) {
        object.put("role", "system");
        developerMessages++;
      }
      for (String field : MESSAGE_REASONING_FIELDS) {
        if (object.remove(field) != null) {
          reasoningRemoved++;
        }
      }
    }
    if (developerMessages > 0) {
      changes.add("turned " + developerMessages + " developer message(s) into system");
    }
    if (reasoningRemoved > 0) {
      changes.add("removed reasoning from " + reasoningRemoved + " history message(s)");
    }
    return changes;
  }
}
