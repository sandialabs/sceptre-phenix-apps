package util

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strconv"

	"github.com/mitchellh/mapstructure"

	"phenix/store"
	"phenix/types"
	ifaces "phenix/types/interfaces"
	"phenix/types/version"
)

func IsDryRun() bool {
	val, ok := os.LookupEnv("PHENIX_DRYRUN")
	if !ok {
		// default to not a dry run if env variable is not present
		return false
	}

	dryrun, err := strconv.ParseBool(val)
	if err != nil {
		// default to not a dry run if value is not a valid boolean
		return false
	}

	return dryrun
}

func DecodeExperiment(body []byte) (*types.Experiment, error) {
	var mapper map[string]any

	err := json.Unmarshal(body, &mapper)
	if err != nil {
		return nil, fmt.Errorf("unable to parse JSON: %w", err)
	}

	var md store.ConfigMetadata

	err = mapstructure.Decode(mapper["metadata"], &md)
	if err != nil {
		return nil, fmt.Errorf("decoding experiment metadata: %w", err)
	}

	iface, err := version.GetVersionedSpecForKind("Experiment", "v1")
	if err != nil {
		return nil, fmt.Errorf("getting versioned spec for experiment: %w", err)
	}

	err = mapstructure.Decode(mapper["spec"], &iface)
	if err != nil {
		return nil, fmt.Errorf("decoding versioned spec: %w", err)
	}

	spec, ok := iface.(ifaces.ExperimentSpec)
	if !ok {
		return nil, errors.New("invalid experiment spec")
	}

	iface, err = version.GetVersionedStatusForKind("Experiment", "v1")
	if err != nil {
		return nil, fmt.Errorf("getting versioned status for experiment: %w", err)
	}

	err = mapstructure.Decode(mapper["status"], &iface)
	if err != nil {
		return nil, fmt.Errorf("decoding versioned status: %w", err)
	}

	status, ok := iface.(ifaces.ExperimentStatus)
	if !ok {
		return nil, errors.New("invalid experiment status")
	}

	return &types.Experiment{Metadata: md, Spec: spec, Status: status, Hosts: nil, VMs: nil}, nil
}
