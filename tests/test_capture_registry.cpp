#include "multidisplay/capture_registry.hpp"

#include <atomic>
#include <cassert>
#include <iostream>
#include <thread>
#include <vector>

struct CaptureContext {
    std::string display;
};

int main() {
    multidisplay::CaptureRegistry<CaptureContext> registry;

    std::atomic<int> created{0};

    auto acquire = [&](const std::string& display) {
        return registry.acquire(display, [&] {
            ++created;
            return std::make_shared<CaptureContext>(
                CaptureContext{display}
            );
        });
    };

    auto ipad = acquire("Meta-1");
    auto phone = acquire("Meta-0");

    assert(ipad != phone);
    assert(ipad->display == "Meta-1");
    assert(phone->display == "Meta-0");

    std::cout << "PASS: independent displays\n";

    auto second_ipad = acquire("Meta-1");

    assert(ipad == second_ipad);
    assert(created == 2);

    std::cout << "PASS: same display shares context\n";

    std::weak_ptr<CaptureContext> old_phone = phone;

    phone.reset();

    assert(old_phone.expired());
    assert(ipad == second_ipad);

    std::cout << "PASS: independent context lifetime\n";

    phone = acquire("Meta-0");

    assert(created == 3);
    assert(phone != ipad);

    std::cout << "PASS: reconnect creates fresh context\n";

    std::vector<std::shared_ptr<CaptureContext>> clients(16);
    std::vector<std::thread> threads;

    for (std::size_t i = 0; i < clients.size(); ++i) {
        threads.emplace_back([&, i] {
            clients[i] = acquire("Meta-2");
        });
    }

    for (auto& thread : threads)
        thread.join();

    for (const auto& client : clients)
        assert(client == clients.front());

    assert(created == 4);

    std::cout << "PASS: concurrent context acquisition\n";

    auto failed = registry.acquire("missing", [] {
        return std::shared_ptr<CaptureContext>{};
    });

    assert(!failed);
    assert(acquire("missing"));

    std::cout << "PASS: failed creation can be retried\n";
    std::cout << "ALL TESTS PASSED\n";
}
