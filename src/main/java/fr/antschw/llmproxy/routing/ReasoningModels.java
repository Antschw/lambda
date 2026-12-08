package fr.antschw.llmproxy.routing;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;

/**
 * Models with a tunable reasoning effort, and the {@code reasoning_effort} values their upstreams
 * accept.
 *
 * <p>Configured as glob patterns (case-insensitive, {@code *} matches anything) mapped to effort
 * lists, e.g. {@code {"*inkling-2-mini*": ["none", "low", "medium", "high", "max"]}}; the first
 * matching pattern wins. For these models the proxy forwards {@code reasoning_effort} instead of
 * dropping it, and the client templates declare one reasoning level per effort.
 */
public final class ReasoningModels {

  /** Known effort values, from the least to the most reasoning. */
  public static final List<String> LEVELS =
      List.of("none", "minimal", "low", "medium", "high", "xhigh", "max");

  /** No reasoning model: {@code reasoning_effort} is always dropped. */
  public static final ReasoningModels NONE = new ReasoningModels(Map.of());

  private record Entry(ModelFilter pattern, List<String> efforts) {}

  private final List<Entry> entries = new ArrayList<>();

  /**
   * @param efforts glob pattern to the efforts accepted by that model, in iteration order; every
   *     effort must be one of {@link #LEVELS}
   * @throws IllegalArgumentException if an effort list is empty or holds an unknown value
   */
  public ReasoningModels(Map<String, List<String>> efforts) {
    efforts.forEach((glob, values) -> {
      if (values.isEmpty()) {
        throw new IllegalArgumentException("no effort listed for '" + glob + "'");
      }
      List<String> sorted =
          values.stream()
              .map(value -> value.trim().toLowerCase(Locale.ROOT))
              .peek(value -> {
                if (!LEVELS.contains(value)) {
                  throw new IllegalArgumentException(
                      "unknown effort '"
                          + value
                          + "' for '"
                          + glob
                          + "', expected one of "
                          + LEVELS);
                }
              })
              .distinct()
              .sorted((a, b) -> Integer.compare(LEVELS.indexOf(a), LEVELS.indexOf(b)))
              .toList();
      entries.add(new Entry(new ModelFilter(List.of(glob), List.of()), sorted));
    });
  }

  /**
   * @param model a model name as requested by a client or listed by the proxy
   * @return the efforts the model accepts, from the least to the most reasoning; empty when the
   *     model is not a reasoning model
   */
  public Optional<List<String>> effortsFor(String model) {
    if (model == null) {
      return Optional.empty();
    }
    return entries.stream().filter(e -> e.pattern().test(model)).findFirst().map(Entry::efforts);
  }

  /**
   * Picks the accepted effort closest to the requested one, so that a client offering more levels
   * than the model (e.g. pi's {@code xhigh}) still gets a valid value. On a tie, the higher effort
   * wins.
   *
   * @param requested the effort sent by the client
   * @param accepted the efforts the model accepts, sorted as returned by {@link #effortsFor}
   * @return the effort to forward; empty when the requested value is not a known effort
   */
  public static Optional<String> closest(String requested, List<String> accepted) {
    int wanted = LEVELS.indexOf(requested.trim().toLowerCase(Locale.ROOT));
    if (wanted < 0) {
      return Optional.empty();
    }
    String best = null;
    int bestDistance = Integer.MAX_VALUE;
    for (String effort : accepted) {
      int distance = Math.abs(LEVELS.indexOf(effort) - wanted);
      if (distance <= bestDistance) {
        best = effort;
        bestDistance = distance;
      }
    }
    return Optional.ofNullable(best);
  }
}
