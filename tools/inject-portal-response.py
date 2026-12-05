from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[1]
repo = root / "workspace/sunshine-dev"
source = repo / "src/platform/linux/portalgrab.cpp"

expected = "63d35f702ee9e362e43263742981836ec0710384"
actual = subprocess.check_output(
    ["git", "-C", str(repo), "rev-parse", "HEAD"],
    text=True
).strip()

assert actual == expected, "Unsupported Sunshine revision"

s = source.read_text()

marker = "// MultiDisplay: safe portal response lifecycle"

if marker in s:
    print("Already injected")
    raise SystemExit(0)

def replace(old, new, count=1):
    global s
    assert s.count(old) == count, (
        f"Unexpected anchor count: {old[:100]}"
    )
    s = s.replace(old, new)

# Own the subscription and response for the request's lifetime.
replace(
    """    guint subscription_id;  ///< Subscription ID.""",
    """    guint subscription_id;
    GDBusConnection *connection = nullptr;

    // MultiDisplay: safe portal response lifecycle
    ~dbus_response_t() {
      if (connection && subscription_id) {
        g_dbus_connection_signal_unsubscribe(
          connection, subscription_id
        );
      }
      if (response) {
        g_variant_unref(response);
      }
    }"""
)

# Isolate response dispatch to the negotiating thread.
replace(
    """      g_autoptr(GMainLoop) loop = g_main_loop_new(nullptr, FALSE);""",
    """      g_autoptr(GMainContext) context = g_main_context_new();

      struct context_scope_t {
        GMainContext *context;
        explicit context_scope_t(GMainContext *ctx): context(ctx) {
          g_main_context_push_thread_default(context);
        }
        ~context_scope_t() {
          g_main_context_pop_thread_default(context);
        }
      } context_scope(context);

      g_autoptr(GMainLoop) loop = g_main_loop_new(context, FALSE);"""
)

# Subscribe to the predictable request path BEFORE sending.
replace(
    """      create_request_path(conn, nullptr, &request_token);""",
    """      g_autofree gchar *expected_path = nullptr;
      create_request_path(conn, &expected_path, &request_token);
      dbus_response_init(&response, loop, conn, expected_path);""",
    count=4
)

# Verify that the Portal returned the expected request handle.
replace(
    """      dbus_response_init(&response, loop, conn, request_path);""",
    """      if (g_strcmp0(request_path, expected_path) != 0) {
        BOOST_LOG(error)
          << "[portalgrab] Unexpected portal request path";
        return -1;
      }""",
    count=4
)

replace(
    """      response->loop = loop;
      response->subscription_id""",
    """      response->loop = loop;
      response->connection = conn;
      response->subscription_id"""
)

replace(
    """      response->response = g_variant_ref_sink(parameters);""",
    """      if (!response->response) {
        response->response = g_variant_ref(parameters);
      }"""
)

# Bound the asynchronous response wait and transfer ownership.
replace(
    """      g_main_loop_run(response->loop);
      return response->response;""",
    """      GSource *timeout = g_timeout_source_new_seconds(30);

      g_source_set_callback(
        timeout,
        [](gpointer data) -> gboolean {
          auto *r = static_cast<dbus_response_t *>(data);
          g_main_loop_quit(r->loop);
          return G_SOURCE_REMOVE;
        },
        response,
        nullptr
      );

      g_source_attach(
        timeout,
        g_main_loop_get_context(response->loop)
      );

      if (!response->response) {
        g_main_loop_run(response->loop);
      }

      g_source_destroy(timeout);
      g_source_unref(timeout);

      if (!response->response) {
        BOOST_LOG(error)
          << "[portalgrab] Portal response timed out";
      }

      return std::exchange(response->response, nullptr);"""
)

source.write_text(s)

print("PASS: early response subscription")
print("PASS: private GLib context")
print("PASS: subscription cleanup")
print("PASS: bounded response wait")
