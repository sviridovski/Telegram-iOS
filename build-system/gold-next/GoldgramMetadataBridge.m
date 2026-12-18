#import <Foundation/Foundation.h>
#import <UIKit/UIKit.h>
#import "Tweak.h"
#import <dlfcn.h>

BOOL goldgramNativeHostPresent(void) {
    return dlsym(RTLD_DEFAULT, "goldgram_native_history_host_v1") != NULL;
}

@interface NSObject (GoldgramNativeArchiveMetadataContract)
+ (void)resolve:(NSDictionary *)request completion:(void (^)(NSDictionary *))completion;
@end

// Runtime-only boundary: Mx does not link against TelegramUI or duplicate peers.
void goldgramResolveNativeMetadata(NSDictionary *request, void (^completion)(NSDictionary *)) {
    Class resolver = NSClassFromString(@"GoldgramNativeArchiveMetadata");
    if (![resolver respondsToSelector:@selector(resolve:completion:)]) {
        completion(@{@"status": @"unavailable", @"items": @[]});
        return;
    }
    // Native Postbox work is bounded and asynchronous. Fall back to IDs if a
    // stalled transaction outlives this screen; never keep the archive loading.
    __block BOOL finished = NO;
    void (^finish)(NSDictionary *) = ^(NSDictionary *answer) {
        if (finished) return;
        finished = YES;
        completion(answer);
    };
    [resolver resolve:request completion:finish];
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 5 * NSEC_PER_SEC), dispatch_get_main_queue(), ^{
        finish(@{@"status": @"unavailable", @"items": @[]});
    });
}

// Theme reads reuse the existing native provider. No duplicate settings/palette.
@interface NSObject (GoldgramArchiveThemeContract)
+ (UIColor *)colorForRole:(NSString *)role;
@end

id goldgramArchiveThemeColor(NSString *role) {
    Class engine = NSClassFromString(@"GoldgramThemeEngine");
    id color = [engine respondsToSelector:@selector(colorForRole:)] ? [engine colorForRole:role] : nil;
    return [color isKindOfClass:UIColor.class] ? color : nil;
}

// BEGIN GOLDGRAM_WRITER_GATE_C
#include <stdint.h>
#include <stdatomic.h>
#include <stdlib.h>
struct GGWriterAtomic { _Atomic(uint64_t) value; };
GGWriterAtomic *goldgram_writer_gate_create(void) {
    GGWriterAtomic *gate = malloc(sizeof(*gate));
    if (gate) atomic_init(&gate->value, 0);
    return gate;
}
void goldgram_writer_gate_destroy(GGWriterAtomic *gate) { free(gate); }
uint64_t goldgram_writer_gate_load(GGWriterAtomic *gate) {
    return atomic_load_explicit(&gate->value, memory_order_acquire);
}
void goldgram_writer_gate_store(GGWriterAtomic *gate, uint64_t value) {
    atomic_store_explicit(&gate->value, value, memory_order_release);
}
void goldgram_writer_gate_clear_if_equal(GGWriterAtomic *gate, uint64_t expected) {
    (void)atomic_compare_exchange_strong_explicit(&gate->value, &expected, 0, memory_order_acq_rel, memory_order_acquire);
}
// END GOLDGRAM_WRITER_GATE_C
