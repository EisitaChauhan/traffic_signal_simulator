#include <stdio.h>
#include <stdlib.h>
#include <pthread.h>
#include <unistd.h>
#include <math.h>
#include <string.h>

#define NUM_LANES 4

typedef struct {
    char name[20];
    int density;          // 0-100%
    double ambulance_prob; // 0-1
    int pedestrian_waiting;
    int speed;            // km/h
    int road_condition;   // 0=Normal,1=Construction,2=Accident
    int max_cycle;
    double priority;
} Lane;

Lane lanes[NUM_LANES];
int anomaly_flags[NUM_LANES]; // 0 = normal, 1 = anomaly
char *lane_names[NUM_LANES] = {"North", "East", "South", "West"};

char *input_file = "input.txt";
char *status_file = "status.txt";

// Read inputs from file
void read_inputs() {
    FILE *f = fopen(input_file, "r");
    if (!f) {
        printf("Error: input.txt not found!\n");
        exit(1);
    }
    for (int i = 0; i < NUM_LANES; ++i) {
        Lane *l = &lanes[i];
        strcpy(l->name, lane_names[i]);
        fscanf(f, "%d %lf %d %d %d %d",
               &l->density,
               &l->ambulance_prob,
               &l->pedestrian_waiting,
               &l->speed,
               &l->road_condition,
               &l->max_cycle);
    }
    fclose(f);
}

// Compute lane priority
void compute_priority() {
    for (int i = 0; i < NUM_LANES; ++i) {
        Lane *l = &lanes[i];
        // Base priority formula
        l->priority = l->density * 0.5 + l->ambulance_prob * 100 + l->pedestrian_waiting * 20;
        // Adjust for road condition
        if (l->road_condition == 1) l->priority *= 0.7; // Construction
        if (l->road_condition == 2) l->priority *= 0.5; // Accident
    }
}

// Detect anomalies
void detect_anomalies() {
    for (int i = 0; i < NUM_LANES; ++i) {
        anomaly_flags[i] = 0;
        Lane *l = &lanes[i];
        if (l->density > 90) anomaly_flags[i] = 1;
        if (l->ambulance_prob > 0.8) anomaly_flags[i] = 1;
        if (l->road_condition == 2) anomaly_flags[i] = 1;
    }
}

// Write status.txt
void write_status(int green_lane) {
    FILE *f = fopen(status_file, "w");
    fprintf(f, "current_green: %s\n", lanes[green_lane].name);
    fprintf(f, "priorities:\n");
    for (int i = 0; i < NUM_LANES; ++i)
        fprintf(f, "- name: %s\n  priority: %.2f\n  ambulance_prob: %.2f\n", lanes[i].name, lanes[i].priority, lanes[i].ambulance_prob);
    fprintf(f, "anomalies:\n");
    for (int i = 0; i < NUM_LANES; ++i)
        fprintf(f, "  %s: %d\n", lanes[i].name, anomaly_flags[i]);
    fclose(f);
}

// Find lane with max priority
int select_green_lane() {
    int max_idx = 0;
    double max_prio = lanes[0].priority;
    for (int i = 1; i < NUM_LANES; ++i) {
        if (lanes[i].priority > max_prio) {
            max_prio = lanes[i].priority;
            max_idx = i;
        }
    }
    return max_idx;
}

int main() {
    while (1) {
        read_inputs();
        compute_priority();
        detect_anomalies();
        int green = select_green_lane();
        write_status(green);
        sleep(lanes[green].max_cycle); // green light duration
    }
    return 0;
}
