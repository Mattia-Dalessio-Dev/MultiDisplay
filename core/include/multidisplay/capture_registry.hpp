#pragma once

#include <map>
#include <memory>
#include <mutex>
#include <string>
#include <utility>

namespace multidisplay {

template<class Context>
class CaptureRegistry {
public:
    template<class Factory>
    std::shared_ptr<Context> acquire(
        const std::string& key,
        Factory&& factory
    ) {
        std::lock_guard lock(mutex_);

        for (auto it = contexts_.begin();
             it != contexts_.end();) {
            if (it->second.expired())
                it = contexts_.erase(it);
            else
                ++it;
        }

        auto it = contexts_.find(key);

        if (it != contexts_.end()) {
            if (auto existing = it->second.lock())
                return existing;
        }

        auto context = std::forward<Factory>(factory)();

        if (context)
            contexts_[key] = context;

        return context;
    }

private:
    std::mutex mutex_;
    std::map<std::string, std::weak_ptr<Context>> contexts_;
};

}
